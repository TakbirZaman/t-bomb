import json
import unittest
from unittest.mock import patch

from providers.adn_sms import ADNClient, ADNError


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit):
        return self.payload[:limit]


class ADNClientTests(unittest.TestCase):
    def setUp(self):
        self.client = ADNClient("key", "secret")

    def test_normalizes_only_bangladesh_e164_numbers(self):
        self.assertEqual(self.client.normalize_bd_mobile("+8801712345678"), "8801712345678")
        for phone in ("01712345678", "+14155552671", "+8801212345678", ""):
            with self.subTest(phone=phone), self.assertRaises(ADNError):
                self.client.normalize_bd_mobile(phone)

    @patch("providers.adn_sms.urlopen")
    def test_balance_check_posts_credentials_without_exposing_them(self, mocked):
        mocked.return_value = FakeResponse({"balance": {"sms": 20},
            "api_response_code": 200, "api_response_message": "SUCCESS"})
        result = self.client.check_balance()
        self.assertEqual(result["balance"]["sms"], 20)
        request = mocked.call_args.args[0]
        self.assertIn("/check-balance", request.full_url)
        self.assertNotIn("key", request.full_url)

    @patch("providers.adn_sms.urlopen")
    def test_send_is_single_sms_and_returns_provider_uid(self, mocked):
        mocked.return_value = FakeResponse({"request_type": "single_sms",
            "sms_uid": "S123456789", "campaign_uid": "C123456789",
            "api_response_code": 200, "api_response_message": "SUCCESS"})
        result = self.client.send_one("+8801712345678", "Hello, this is a test.")
        self.assertEqual(result["sms_uid"], "S123456789")
        body = mocked.call_args.args[0].data.decode()
        self.assertIn("request_type=SINGLE_SMS", body)
        self.assertIn("mobile=8801712345678", body)
        self.assertNotIn("GENERAL_CAMPAIGN", body)

    @patch("providers.adn_sms.urlopen")
    def test_bangla_message_uses_unicode_type(self, mocked):
        mocked.return_value = FakeResponse({"sms_uid": "S123456789",
            "api_response_code": 200, "api_response_message": "SUCCESS"})
        self.client.send_one("+8801712345678", "পরীক্ষামূলক বার্তা")
        self.assertIn("message_type=UNICODE", mocked.call_args.args[0].data.decode())

    @patch("providers.adn_sms.urlopen")
    def test_provider_rejection_is_not_reported_as_success(self, mocked):
        mocked.return_value = FakeResponse({"api_response_code": 400,
            "api_response_message": "FAILED",
            "error": {"error_code": 3001, "error_message": "INVALID_CREDENTIAL"}})
        with self.assertRaisesRegex(ADNError, "INVALID_CREDENTIAL"):
            self.client.check_balance()

    def test_missing_credentials_fail_closed(self):
        with self.assertRaises(ADNError):
            ADNClient("", "")


if __name__ == "__main__":
    unittest.main()
