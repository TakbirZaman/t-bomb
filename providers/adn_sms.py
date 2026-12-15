"""Minimal single-recipient ADN SMS API client for Bangladesh.

Only single-message operations are exposed. No campaign or bulk methods exist.
"""
from __future__ import annotations

import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE_URL = "https://portal.adnsms.com"
BD_MOBILE_RE = re.compile(r"^\+8801[3-9]\d{8}$")


class ADNError(RuntimeError):
    """Sanitized provider/API error."""


class ADNClient:
    def __init__(self, api_key: str | None = None, api_secret: str | None = None,
                 timeout: float = 15.0):
        self.api_key = api_key or os.getenv("ADN_API_KEY", "")
        self.api_secret = api_secret or os.getenv("ADN_API_SECRET", "")
        self.timeout = timeout
        if not self.api_key or not self.api_secret:
            raise ADNError("Set ADN_API_KEY and ADN_API_SECRET in the environment.")

    @staticmethod
    def normalize_bd_mobile(phone: str) -> str:
        value = (phone or "").strip()
        if not BD_MOBILE_RE.fullmatch(value):
            raise ADNError("Recipient must be a Bangladesh mobile number in +8801XXXXXXXXX format.")
        return value[1:]

    def _post(self, path: str, fields: dict[str, str]) -> dict:
        payload = {"api_key": self.api_key, "api_secret": self.api_secret, **fields}
        request = Request(
            BASE_URL + path,
            data=urlencode(payload).encode("utf-8"),
            headers={"Accept": "application/json",
                     "Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read(1024 * 128)
                status = response.status
        except HTTPError as exc:
            raise ADNError(f"ADN HTTP error ({exc.code}). Check account/API access.") from None
        except (URLError, TimeoutError, OSError):
            raise ADNError("Could not reach ADN API. Check network, DNS, TLS and timeout.") from None
        if status < 200 or status >= 300:
            raise ADNError(f"ADN returned HTTP {status}.")
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ADNError("ADN returned a non-JSON response.") from None
        if not isinstance(data, dict):
            raise ADNError("ADN returned an unexpected response.")
        return data

    @staticmethod
    def _require_success(data: dict) -> dict:
        if data.get("api_response_code") != 200 or data.get("api_response_message") != "SUCCESS":
            error = data.get("error") or {}
            code = error.get("error_code", data.get("api_response_code", "unknown"))
            message = error.get("error_message", data.get("api_response_message", "request failed"))
            raise ADNError(f"ADN rejected the request (code {code}: {message}).")
        return data

    def check_balance(self) -> dict:
        return self._require_success(self._post("/api/v1/secure/check-balance", {}))

    def send_one(self, phone: str, message: str) -> dict:
        if not isinstance(message, str) or not message.strip() or len(message) > 500:
            raise ADNError("Message must contain 1 to 500 characters.")
        data = self._post("/api/v1/secure/send-sms", {
            "request_type": "SINGLE_SMS",
            "message_type": "UNICODE" if not message.isascii() else "TEXT",
            "mobile": self.normalize_bd_mobile(phone),
            "message_body": message.strip(),
        })
        return self._require_success(data)

    def get_sms_status(self, sms_uid: str) -> dict:
        if not re.fullmatch(r"[A-Za-z0-9_-]{4,80}", sms_uid or ""):
            raise ADNError("Invalid ADN SMS UID.")
        data = self._post("/api/v1/secure/sms-status", {"sms_uid": sms_uid})
        return self._require_success(data)
