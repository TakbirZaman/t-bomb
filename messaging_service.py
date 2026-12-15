"""Opt-in, rate-limited SMS service using Twilio Programmable Messaging."""
from __future__ import annotations
import hashlib, hmac, os, re, sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import wraps
from pathlib import Path
from flask import Flask, jsonify, request
from twilio.request_validator import RequestValidator
from twilio.rest import Client

E164_RE = re.compile(r"^\+[1-9]\d{7,14}$")
ALLOWED_STATUSES = {"accepted", "queued", "sending", "sent", "delivered", "undelivered", "failed", "canceled", "read"}

def utc_now():
    return datetime.now(timezone.utc).isoformat()

@contextmanager
def _connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def _init_db(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with _connect(path) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS consents (
            phone TEXT PRIMARY KEY, active INTEGER NOT NULL,
            source TEXT NOT NULL, confirmed_at TEXT NOT NULL)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS messages (
            sid TEXT PRIMARY KEY, phone TEXT NOT NULL, body_sha256 TEXT NOT NULL,
            status TEXT NOT NULL, error_code TEXT, created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL)""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_phone_time ON messages(phone, created_at)")

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        DATABASE=os.getenv("TBOMB_DATABASE", "instance/tbomb-messaging.sqlite3"),
        API_TOKEN=os.getenv("TBOMB_API_TOKEN", ""),
        TWILIO_ACCOUNT_SID=os.getenv("TWILIO_ACCOUNT_SID", ""),
        TWILIO_AUTH_TOKEN=os.getenv("TWILIO_AUTH_TOKEN", ""),
        TWILIO_FROM_NUMBER=os.getenv("TWILIO_FROM_NUMBER", ""),
        TWILIO_MESSAGING_SERVICE_SID=os.getenv("TWILIO_MESSAGING_SERVICE_SID", ""),
        PUBLIC_BASE_URL=os.getenv("PUBLIC_BASE_URL", "").rstrip("/"),
        DAILY_LIMIT=20, RECIPIENT_COOLDOWN_SECONDS=60,
    )
    if test_config:
        app.config.update(test_config)
    _init_db(app.config["DATABASE"])

    def authorized(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            expected = app.config["API_TOKEN"]
            supplied = request.headers.get("Authorization", "")
            supplied = supplied.removeprefix("Bearer ").strip()
            if not expected or not hmac.compare_digest(supplied, expected):
                return jsonify(error="unauthorized"), 401
            return fn(*args, **kwargs)
        return wrapper

    def valid_phone(phone):
        return bool(E164_RE.fullmatch(phone or ""))

    @app.get("/health")
    def health():
        configured = bool(app.config["TWILIO_ACCOUNT_SID"] and app.config["TWILIO_AUTH_TOKEN"] and
            (app.config["TWILIO_FROM_NUMBER"] or app.config["TWILIO_MESSAGING_SERVICE_SID"]))
        return jsonify(service="tbomb-opt-in-sms", status="ready" if configured else "configuration_required",
                       provider="twilio", database="ready", credentials_configured=configured)

    @app.post("/api/consents")
    @authorized
    def record_consent():
        data = request.get_json(silent=True) or {}
        phone, action = str(data.get("phone", "")).strip(), str(data.get("action", "opt_in")).lower()
        source = str(data.get("source", "")).strip()[:200]
        if not valid_phone(phone):
            return jsonify(error="phone must be E.164"), 400
        if action not in {"opt_in", "opt_out"}:
            return jsonify(error="action must be opt_in or opt_out"), 400
        if action == "opt_in" and data.get("recipient_confirmed") is not True:
            return jsonify(error="recipient_confirmed=true is required for opt-in"), 400
        if not source:
            return jsonify(error="source is required for the consent audit trail"), 400
        with _connect(app.config["DATABASE"]) as conn:
            conn.execute("""INSERT INTO consents(phone, active, source, confirmed_at) VALUES (?, ?, ?, ?)
                ON CONFLICT(phone) DO UPDATE SET active=excluded.active, source=excluded.source,
                confirmed_at=excluded.confirmed_at""",
                (phone, 1 if action == "opt_in" else 0, source, utc_now()))
        return jsonify(phone=phone, consent="active" if action == "opt_in" else "revoked"), 200

    @app.post("/api/messages")
    @authorized
    def send_message():
        data = request.get_json(silent=True) or {}
        phone, body = str(data.get("to", "")).strip(), str(data.get("body", "")).strip()
        if not valid_phone(phone):
            return jsonify(error="to must be a valid E.164 phone number"), 400
        if not body or len(body) > 1600:
            return jsonify(error="body must contain 1 to 1600 characters"), 400
        with _connect(app.config["DATABASE"]) as conn:
            consent = conn.execute("SELECT active FROM consents WHERE phone=?", (phone,)).fetchone()
            if not consent or consent["active"] != 1:
                return jsonify(error="no active recipient opt-in on record"), 403
            recent = conn.execute("""SELECT COUNT(*) AS n FROM messages
                WHERE phone=? AND julianday(created_at) >= julianday('now', ?)""", (phone, '-' + str(int(app.config['RECIPIENT_COOLDOWN_SECONDS'])) + ' seconds')).fetchone()["n"]
            daily = conn.execute("""SELECT COUNT(*) AS n FROM messages
                WHERE julianday(created_at) >= julianday('now', '-1 day')""").fetchone()["n"]
        if recent:
            return jsonify(error="recipient cooldown active; wait at least 60 seconds"), 429
        if daily >= int(app.config["DAILY_LIMIT"]):
            return jsonify(error="daily account message limit reached"), 429
        if not app.config["TWILIO_ACCOUNT_SID"] or not app.config["TWILIO_AUTH_TOKEN"]:
            return jsonify(error="Twilio credentials are not configured"), 503
        if not app.config["TWILIO_FROM_NUMBER"] and not app.config["TWILIO_MESSAGING_SERVICE_SID"]:
            return jsonify(error="configure a Twilio sender or Messaging Service SID"), 503
        if not app.config["PUBLIC_BASE_URL"].startswith("https://"):
            return jsonify(error="PUBLIC_BASE_URL must be a public HTTPS URL for signed callbacks"), 503
        callback = app.config["PUBLIC_BASE_URL"] + "/webhooks/twilio/status"
        try:
            client = Client(app.config["TWILIO_ACCOUNT_SID"], app.config["TWILIO_AUTH_TOKEN"])
            params = {"to": phone, "body": body, "status_callback": callback}
            if app.config["TWILIO_MESSAGING_SERVICE_SID"]:
                params["messaging_service_sid"] = app.config["TWILIO_MESSAGING_SERVICE_SID"]
            else:
                params["from_"] = app.config["TWILIO_FROM_NUMBER"]
            message = client.messages.create(**params)
        except Exception as exc:
            app.logger.exception("Twilio message creation failed")
            return jsonify(error="provider_request_failed", detail=str(exc)[:300]), 502
        created = utc_now()
        with _connect(app.config["DATABASE"]) as conn:
            conn.execute("""INSERT INTO messages
                (sid, phone, body_sha256, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (message.sid, phone, hashlib.sha256(body.encode()).hexdigest(),
                 str(message.status or "accepted"), created, created))
        return jsonify(sid=message.sid, status=str(message.status or "accepted"),
                       delivery="pending", note="Provider acceptance is not proof of handset delivery."), 202

    @app.post("/webhooks/twilio/status")
    def twilio_status():
        token, signature = app.config["TWILIO_AUTH_TOKEN"], request.headers.get("X-Twilio-Signature", "")
        if not token:
            return jsonify(error="webhook validation is not configured"), 503
        public_base = app.config["PUBLIC_BASE_URL"]
        callback_url = public_base + request.path if public_base else request.url
        if request.query_string:
            callback_url += "?" + request.query_string.decode("utf-8")
        if not RequestValidator(token).validate(callback_url, request.form, signature):
            return jsonify(error="invalid Twilio signature"), 403
        sid, status = request.form.get("MessageSid", ""), request.form.get("MessageStatus", "").lower()
        error_code = request.form.get("ErrorCode") or None
        if not sid or status not in ALLOWED_STATUSES:
            return jsonify(error="missing or unsupported status callback fields"), 400
        with _connect(app.config["DATABASE"]) as conn:
            result = conn.execute("""UPDATE messages SET status=?, error_code=?, updated_at=? WHERE sid=?""",
                                  (status, error_code, utc_now(), sid))
            if result.rowcount == 0:
                return jsonify(error="unknown message SID"), 404
        return ("", 204)

    @app.get("/api/messages/<sid>")
    @authorized
    def message_status(sid):
        with _connect(app.config["DATABASE"]) as conn:
            row = conn.execute("""SELECT sid, phone, status, error_code, created_at, updated_at
                FROM messages WHERE sid=?""", (sid,)).fetchone()
        if not row:
            return jsonify(error="message not found"), 404
        return jsonify(dict(row)), 200
    return app

app = create_app()
if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")))
