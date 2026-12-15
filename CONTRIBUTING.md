# Contributing

Thanks for helping maintain this project.

## Development setup

Use a virtual environment and install the pinned project requirements:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Before opening a pull request

Run all local checks:

```powershell
python -m py_compile bomber.py utils\provider.py utils\decorators.py
python -m unittest discover -s tests -v
python bomber.py --check
python bomber.py --dry-run
```

The GitHub Actions matrix validates Windows and Ubuntu with Python 3.10–3.14.

## Runtime and integration policy

- Keep the historical third-party endpoint catalogue as reference data only.
- Do not add bulk messaging, call-flooding, or unsolicited-contact behavior.
- Any future messaging integration must use a provider-owned test environment or a verified, explicitly opted-in recipient.
- Keep credentials in environment variables or a secret manager. Never commit API keys, tokens, phone numbers, or personal data.
- Add tests for both successful responses and failure cases; do not treat an HTTP 2xx response as proof of message delivery.
- Keep network access out of unit tests. Use mocks or provider sandboxes for integration tests.

## Pull requests

Describe the user-visible change, the test commands you ran, and any platform-specific limitations. Do not mark a change as production-tested unless it has been verified in the target environment.
