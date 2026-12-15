# Historical provider catalogue audit

Source: apidata.json, version 2.3.5. It contains 48 records: 41 SMS-trigger records, 4 call-trigger records, and 3 email-trigger records.

## Result

**Live status: unverified for every historical entry.** The catalogue contains third-party application registration/login/OTP endpoints, not contracted messaging-provider APIs. A hostname resolving or an HTTP response would not establish permission, current availability, or message delivery. These endpoints are intentionally not probed or called by this project.

## SMS records

- India (+91): confirmtkt, justdial, allensolly, frotels, gapoon, housing, porter, cityflo, nnnow, ajio, happyeasygo, unacademy, treebo, airtel, pharmeasy, mylescars, grofers, dream11, cashify, paytm, kfc-in, indialends.
- Libya (+218): 3Via, Winmore, Lingo, Bekam.
- Nepal (+977): Daraz Nepal, Clamphook.
- Multi-region: flipkart, qlean, mailru, tinder, youla, ivi, delitime, icq, ivitv, indialends, redbus, newtonschools, qiwi.

## Call records

- India (+91): makaan, realestate, magicbricks, career360.

## Email records

- Multi-region: themezee, credible_init, credible_mail.

## Classification

- Verified working: none. No historical endpoint was safely live-tested, and no provider-owner authorization or sandbox credentials are available.
- Supported provider integration: Twilio Programmable Messaging is implemented separately in messaging_service.py.
- Dead versus alive: cannot responsibly classify historical endpoints from static JSON. Their present status remains unknown.
