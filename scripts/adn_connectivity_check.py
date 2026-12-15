"""ADN Bangladesh SMS connectivity and one-recipient verification CLI."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from providers.adn_sms import ADNClient, ADNError


def main() -> int:
    parser = argparse.ArgumentParser(description="Check ADN SMS API connectivity; optionally send one consented test SMS.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check-balance", action="store_true", help="Make a non-sending authenticated API request.")
    group.add_argument("--send-to", help="Send exactly one SMS to your own/consenting +8801XXXXXXXXX number.")
    group.add_argument("--check-status", metavar="SMS_UID", help="Poll the delivery status for one ADN SMS UID.")
    parser.add_argument("--message", help="Message body required with --send-to.")
    parser.add_argument("--confirm-recipient-consent", action="store_true",
                        help="Required acknowledgement that the recipient explicitly agreed.")
    args = parser.parse_args()

    try:
        client = ADNClient()
        if args.check_balance:
            result = client.check_balance()
            print(json.dumps({"connectivity": "authenticated", "balance": result.get("balance"),
                              "api_response_code": result.get("api_response_code")}, ensure_ascii=False))
            return 0
        if args.check_status:
            result = client.get_sms_status(args.check_status)
            sms = result.get("sms") or {}
            print(json.dumps({"provider": "ADN", "sms_uid": sms.get("sms_uid"),
                              "status": sms.get("sms_status"), "campaign_uid": sms.get("campaign_uid")},
                             ensure_ascii=False))
            return 0
        if not args.message:
            parser.error("--message is required with --send-to")
        if not args.confirm_recipient_consent:
            parser.error("--confirm-recipient-consent is required before sending")
        result = client.send_one(args.send_to, args.message)
        print(json.dumps({"provider": "ADN", "api_acceptance": "accepted",
                          "sms_uid": result.get("sms_uid"),
                          "campaign_uid": result.get("campaign_uid"),
                          "delivery": "not_yet_verified",
                          "next_step": "Run --check-status with the returned sms_uid."}, ensure_ascii=False))
        return 0
    except ADNError as exc:
        print(f"ADN check failed: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
