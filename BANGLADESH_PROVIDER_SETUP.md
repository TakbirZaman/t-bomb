# Bangladesh SMS provider connectivity (ADN)

This integration adds a documented Bangladesh SMS gateway without reactivating the historical TBomb OTP-trigger catalogue. It exposes only balance lookup, one-recipient SMS, and status lookup. There is no bulk/campaign method.

## Provider documentation

ADN's published API documents:
- Balance check: POST https://portal.adnsms.com/api/v1/secure/check-balance
- Single SMS: POST https://portal.adnsms.com/api/v1/secure/send-sms with request_type=SINGLE_SMS
- Delivery status lookup: POST https://portal.adnsms.com/api/v1/secure/sms-status with the returned sms_uid
- Authentication: api_key and api_secret form fields
- Bangladesh number format in the API examples: country code 880 followed by the mobile number

Official docs: https://portal.adnsms.com/client/api/documentation

ADN's help page advertises a 20-SMS signup trial: https://adndiginet.com/faq-and-help. Confirm trial eligibility, pricing, sender identity and network coverage directly with ADN before using a paid route.

## Windows PowerShell setup

Create an ADN account yourself and obtain API credentials from its portal. Do not send credentials in chat or commit them.

~~~powershell
python -m pip install -r requirements.txt
$env:ADN_API_KEY = "YOUR_API_KEY"
$env:ADN_API_SECRET = "YOUR_API_SECRET"

# Non-sending authenticated connectivity and balance check
python .\scripts\adn_connectivity_check.py --check-balance
~~~

A successful balance response proves that the API host is reachable and the account credentials are accepted. It does not prove SMS delivery.

## One-recipient test

Use only a number you own or a recipient who explicitly consented to receive the test. The script rejects non-Bangladesh E.164 numbers and requires an explicit CLI acknowledgement.

~~~powershell
python .\scripts\adn_connectivity_check.py --send-to "+8801XXXXXXXXX" --message "TBomb ADN connectivity test. No action is required." --confirm-recipient-consent
~~~

The returned sms_uid means ADN accepted the request; it is not proof of delivery. Query the status:

~~~powershell
python .\scripts\adn_connectivity_check.py --check-status "SXXXXXXXXXXXX"
~~~

ADN's published API describes status polling. This integration does not claim webhook support because the reviewed API reference does not document a delivery callback URL.

## Status definitions

- authenticated: balance endpoint accepted credentials.
- api_acceptance=accepted: provider returned a successful send response and an SMS UID.
- sms_status=SUCCESS: provider's status endpoint reports success. Confirm with the recipient's handset when validating end-to-end delivery.
- HTTP/API rejection, timeout, malformed response, or unknown status: not delivered/unknown; investigate before retrying to avoid duplicate messages.

## Safety and operational limits

- One recipient per send request.
- Explicit recipient consent is required.
- No OTP trigger automation, bulk campaigns, call blasts, or third-party endpoint catalogue probing.
- Never log or print API keys/secrets.
- Keep TLS verification enabled; the client uses Python's default HTTPS certificate validation.
- Do not retry ambiguous timeouts automatically; the provider may have accepted the message before the connection failed.
