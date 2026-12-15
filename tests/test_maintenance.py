import contextlib
import io
import unittest
from unittest.mock import patch

import bomber
from utils.provider import APIProvider


class MaintenanceTests(unittest.TestCase):
    def test_country_data_loads_from_project_directory(self):
        data = bomber.readisdc()
        self.assertIn("880", data["isdcodes"])

    def test_provider_catalogue_loads_without_network(self):
        provider = APIProvider("880", "0000000", "sms")
        self.assertIsNotNone(provider.api_version)
        self.assertIsInstance(provider.api_providers, list)

    def test_provider_request_fails_closed(self):
        provider = APIProvider("880", "0000000", "sms")
        with self.assertRaisesRegex(RuntimeError, "disabled"):
            provider.request()

    def test_hit_records_blocked_dispatch_error(self):
        provider = APIProvider("880", "0000000", "sms")
        self.assertFalse(provider.hit())
        self.assertIsInstance(provider.last_error, RuntimeError)
        self.assertIn("disabled", str(provider.last_error).lower())

    def test_empty_provider_selection_is_safe(self):
        provider = APIProvider("000", "0000000", "sms")
        provider.api_providers = []
        provider.select_api()
        self.assertEqual(provider.index, -1)
        self.assertIsNone(provider.config)
        self.assertFalse(provider.remove())

    def test_dry_run_reports_no_external_messages(self):
        output = io.StringIO()
        with patch.object(bomber, "clr"), contextlib.redirect_stdout(output):
            bomber.workernode("sms", "000", "0000000", 1, 0, 1, prompt=False)
        self.assertIn("No SMS, calls, emails, or external API requests were sent.", output.getvalue())

    def test_self_check_passes(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertTrue(bomber.run_self_check())
        self.assertIn("Network dispatch: disabled (expected)", output.getvalue())

    def test_interactive_input_rejects_invalid_count_and_nonfinite_delay(self):
        answers = ["0", "2", "nan", "2", "0.5", "99"]
        output = io.StringIO()
        with (
            patch.object(bomber, "clr"),
            patch.object(bomber, "bann_text"),
            patch.object(bomber, "workernode") as worker,
            patch("builtins.input", side_effect=answers),
            contextlib.redirect_stdout(output),
        ):
            bomber.selectnode("sms")
        worker.assert_called_once_with("sms", "000", "0000000", 2, 0.5, 2)
        self.assertIn("job count must be at least 1", output.getvalue())
        self.assertIn("finite, non-negative", output.getvalue())


if __name__ == "__main__":
    unittest.main()
