"""Make a real HTTPS request to Twilio's non-billable test-credential SMS endpoint.

This only simulates message creation. It never sends a message to a handset.
"""
import os
import sys
from twilio.rest import Client

def main():
    if os.getenv("TWILIO_TEST_MODE") != "1":
        raise SystemExit("Refusing to run: set TWILIO_TEST_MODE=1 explicitly.")
    sid = os.getenv("TWILIO_TEST_ACCOUNT_SID", "")
    token = os.getenv("TWILIO_TEST_AUTH_TOKEN", "")
    if not sid or not token:
        raise SystemExit("Set TWILIO_TEST_ACCOUNT_SID and TWILIO_TEST_AUTH_TOKEN.")
    client = Client(sid, token)
    message = client.messages.create(
        from_="+15005550006",
        to="+15005550006",
        body="TBomb provider sandbox connectivity check",
    )
    print("Twilio API request accepted.")
    print("Message SID:", message.sid)
    print("Provider status:", message.status)
    print("Delivery: simulated only; test credentials do not contact phones or trigger callbacks.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
