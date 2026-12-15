import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from messaging_service import create_app
from twilio.request_validator import RequestValidator

class MessagingServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.temp.name) / "test.sqlite3")
        self.app = create_app({"TESTING": True, "DATABASE": self.db, "API_TOKEN": "test-api-token",
            "TWILIO_ACCOUNT_SID": "AC" + "1" * 32, "TWILIO_AUTH_TOKEN": "test-auth-token",
            "TWILIO_FROM_NUMBER": "+15005550006", "PUBLIC_BASE_URL": "https://example.test",
            "DAILY_LIMIT": 20, "RECIPIENT_COOLDOWN_SECONDS": 60})
        self.client = self.app.test_client()
        self.headers = {"Authorization": "Bearer test-api-token"}
        self.phone = "+14155552671"
        self.client.post("/api/consents", json={"phone": self.phone, "action": "opt_in",
            "recipient_confirmed": True, "source": "unit-test"}, headers=self.headers)

    def tearDown(self):
        self.temp.cleanup()

    def test_health_does_not_expose_secrets(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["credentials_configured"])
        self.assertNotIn("test-auth-token", response.get_data(as_text=True))

    def test_auth_required(self):
        response = self.client.post("/api/messages", json={"to": self.phone, "body": "hello"})
        self.assertEqual(response.status_code, 401)

    def test_send_requires_recorded_opt_in(self):
        response = self.client.post("/api/messages", json={"to": "+14155550000", "body": "hello"},
                                    headers=self.headers)
        self.assertEqual(response.status_code, 403)

    def test_opt_in_requires_recipient_confirmation(self):
        response = self.client.post("/api/consents", json={"phone": "+14155550000",
            "action": "opt_in", "source": "test"}, headers=self.headers)
        self.assertEqual(response.status_code, 400)

    def test_opt_out_revokes_consent(self):
        self.client.post("/api/consents", json={"phone": self.phone, "action": "opt_out",
            "source": "recipient STOP"}, headers=self.headers)
        response = self.client.post("/api/messages", json={"to": self.phone, "body": "hello"},
                                    headers=self.headers)
        self.assertEqual(response.status_code, 403)

    @patch("messaging_service.Client")
    def test_single_opted_in_message_records_provider_sid(self, client_cls):
        fake = type("Message", (), {"sid": "SM" + "2" * 32, "status": "queued"})()
        client_cls.return_value.messages.create.return_value = fake
        response = self.client.post("/api/messages", json={"to": self.phone, "body": "one message"},
                                    headers=self.headers)
        self.assertEqual(response.status_code, 202)
        client_cls.return_value.messages.create.assert_called_once()
        status = self.client.get("/api/messages/" + fake.sid, headers=self.headers)
        self.assertEqual(status.json["status"], "queued")

    @patch("messaging_service.Client")
    def test_recipient_cooldown_blocks_immediate_repeat(self, client_cls):
        fake = type("Message", (), {"sid": "SM" + "4" * 32, "status": "queued"})()
        client_cls.return_value.messages.create.return_value = fake
        payload = {"to": self.phone, "body": "single notification"}
        first = self.client.post("/api/messages", json=payload, headers=self.headers)
        second = self.client.post("/api/messages", json=payload, headers=self.headers)
        self.assertEqual(first.status_code, 202)
        self.assertEqual(second.status_code, 429)
        client_cls.return_value.messages.create.assert_called_once()

    def test_webhook_rejects_invalid_signature(self):
        response = self.client.post("/webhooks/twilio/status",
            data={"MessageSid": "SM" + "2" * 32, "MessageStatus": "delivered"},
            headers={"X-Twilio-Signature": "invalid"})
        self.assertEqual(response.status_code, 403)

    @patch("messaging_service.Client")
    def test_signed_delivery_callback_updates_persisted_status(self, client_cls):
        fake = type("Message", (), {"sid": "SM" + "3" * 32, "status": "queued"})()
        client_cls.return_value.messages.create.return_value = fake
        self.client.post("/api/messages", json={"to": self.phone, "body": "callback test"},
                         headers=self.headers)
        callback_url = "https://example.test/webhooks/twilio/status"
        params = {"MessageSid": fake.sid, "MessageStatus": "delivered"}
        signature = RequestValidator("test-auth-token").compute_signature(callback_url, params)
        callback = self.client.post("/webhooks/twilio/status", data=params,
                                    headers={"X-Twilio-Signature": signature})
        self.assertEqual(callback.status_code, 204)
        status = self.client.get("/api/messages/" + fake.sid, headers=self.headers)
        self.assertEqual(status.json["status"], "delivered")

if __name__ == "__main__":
    unittest.main()
