# Opt-in SMS integration (Twilio)

This is an additive messaging path. It does not reactivate TBomb's historical OTP-trigger endpoints or restore bulk SMS/call loops. Original TBomb modes remain local-only.

## Provider and Bangladesh constraints

The adapter uses Twilio Programmable Messaging. Official documentation:
- API: https://www.twilio.com/docs/messaging/api
- Message resource and status callbacks: https://www.twilio.com/docs/messaging/api/message-resource
- Webhook validation: https://www.twilio.com/docs/usage/webhooks/messaging-webhooks
- Test credentials: https://www.twilio.com/docs/iam/test-credentials
- Bangladesh requirements: https://www.twilio.com/en-us/guidelines/bd/sms

Twilio's published Bangladesh guidance says two-way SMS is not supported. Grameenphone, Robi/Axiata, and Teletalk require registered alphanumeric sender IDs. Long-code and short-code support is restricted. Confirm the current route and sender approval in the Twilio Console before production use. Obtain recipient opt-in and follow local requirements.

## Install and configure

Python 3.10+:

~~~powershell
python -m pip install -r requirements.txt
$env:TBOMB_API_TOKEN = "generate-a-long-random-secret"
$env:TWILIO_ACCOUNT_SID = "AC..."
$env:TWILIO_AUTH_TOKEN = "..."
$env:TWILIO_MESSAGING_SERVICE_SID = "MG..."
# Or configure TWILIO_FROM_NUMBER instead.
$env:PUBLIC_BASE_URL = "https://your-public-host.example"
python messaging_service.py
~~~

The service binds to localhost by default. Deploy behind an HTTPS reverse proxy and set PUBLIC_BASE_URL to the exact public origin. Twilio callback signatures are validated with the official SDK.

## API

All /api routes require Authorization: Bearer <TBOMB_API_TOKEN>.

1. Record opt-in only after actual recipient consent:
~~~json
{"phone":"+14155552671","action":"opt_in","recipient_confirmed":true,"source":"web signup form"}
~~~
The recipient_confirmed field is an application assertion, not independent proof. Retain the underlying consent evidence, notice text, timestamp, and source in your own system. Revoke with action=opt_out.

2. Send one message to one opted-in E.164 recipient:
~~~json
{"to":"+14155552671","body":"Your appointment is confirmed."}
~~~
POST /api/messages. Enforced limits: 60-second recipient cooldown, 20 messages per rolling account day, no bulk endpoint, 1,600-character maximum.

3. Query status: GET /api/messages/{MessageSid}.

4. Configure the Twilio status callback URL as:
https://your-public-host.example/webhooks/twilio/status

The service records provider acceptance separately from later callback delivery status.

## Sandbox versus live delivery

### Non-billable provider API smoke test

If you already have legacy Twilio test credentials, run a real HTTPS API request without sending a handset message:

~~~powershell
$env:TWILIO_TEST_MODE = "1"
$env:TWILIO_TEST_ACCOUNT_SID = "AC..."
$env:TWILIO_TEST_AUTH_TOKEN = "..."
python scripts/twilio_sandbox_smoke.py
~~~

The script refuses to run unless TWILIO_TEST_MODE=1 and uses Twilio's documented magic test sender and recipient. It proves API authentication/request acceptance only. Twilio states that test-credential messages do not reach phones and do not trigger callbacks. New Twilio Console accounts may not be able to create legacy test credentials; a trial account is the alternative, but trial messages are real messages to verified recipients.


Twilio legacy test credentials can validate request formatting and simulate accepted/rejected creation, but test-credential messages do not reach phones and do not trigger status callbacks. A trial/live account and publicly reachable HTTPS callback are required to verify real carrier delivery.

No Twilio credentials are present in this repository. CI can test the application with mocked provider calls, but a real sandbox request and callback cannot be executed until test credentials are configured as environment variables. Never send credentials in chat or commit them.

## Verified implementation state

- Twilio SDK adapter: implemented.
- Consent gate, authenticated API, cooldown, daily cap, SQLite status store: implemented.
- Signed Twilio callback validation: implemented.
- Real sandbox request: not run; credentials unavailable.
- Real handset delivery: not verified; requires eligible account, approved sender, supported route, and public HTTPS callback.
- Historical endpoint catalogue: retained as reference only; no live probes or delivery claims.
