# Start here: install, verify, and test TBomb

Use this section first after cloning. These checks validate the local Python environment and the maintenance branch's safety guard. They do **not** send SMS, place calls, send email, or contact third-party services.

## 1. Windows PowerShell quick test

```powershell
git clone https://github.com/TakbirZaman/t-bomb.git
cd t-bomb
git switch maintenance/windows-safe-dry-run

py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Validate dependencies, local JSON files, and the blocked network-dispatch guard
python .\bomber.py --check

# Run the original interface in local-only dry-run mode
python .\bomber.py --dry-run

# Run regression tests and Python syntax checks
python -m unittest discover -s tests -v
python -m py_compile bomber.py utils\provider.py utils\decorators.py
```

If PowerShell prevents virtual-environment activation, use the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\bomber.py --check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m py_compile bomber.py utils\provider.py utils\decorators.py
```

## 2. Linux / macOS quick test

```bash
git clone https://github.com/TakbirZaman/t-bomb.git
cd t-bomb
git switch maintenance/windows-safe-dry-run
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python bomber.py --check
python bomber.py --dry-run
python -m unittest discover -s tests -v
python -m py_compile bomber.py utils/provider.py utils/decorators.py
```

## 3. Expected results

- `--check` prints `Environment check: OK`, confirms local data loads, and reports that network dispatch is disabled.
- `--dry-run` prints `TBomb SAFE DRY-RUN` and confirms no external messages were sent.
- The unittest command should finish with `OK` and all regression tests passing.
- The compile command should exit without a syntax error.

If a command fails, copy the complete terminal output (including the command) when reporting the issue.

---

# TBomb — maintained Windows compatibility branch

This repository is a maintenance fork of the archived TBomb project. The original upstream project and its historical endpoint catalogue are preserved for reference.

> **Safety and runtime status:** this branch does not send SMS, place calls, send email, or contact the historical third-party endpoints. The old endpoint catalogue is retained as data only. All application modes are local-only simulations. Do not interpret a simulated job or a historical API response string as a delivered message.

## Requirements

- Python 3.10 or newer
- Git (to clone the repository)

## Windows PowerShell setup

```powershell
git clone https://github.com/TakbirZaman/t-bomb.git
cd t-bomb
git switch maintenance/windows-safe-dry-run
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python .\bomber.py --check
python .\bomber.py --dry-run
```

If PowerShell blocks virtual-environment activation, run the environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe .\bomber.py --check
.\.venv\Scripts\python.exe .\bomber.py --dry-run
```

## Other platforms

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python bomber.py --check
python bomber.py --dry-run
```

## Command reference

| Command | Purpose |
|---|---|
| `python bomber.py --check` | Validate the required dependency, local JSON data, and disabled-dispatch guard. No network access. |
| `python bomber.py --dry-run` | Run one local-only simulation. |
| `python bomber.py --sms` | Interactive local-only SMS-mode simulation. |
| `python bomber.py --call` | Interactive local-only call-mode simulation. |
| `python bomber.py --mail` | Interactive local-only mail-mode simulation. |
| `python bomber.py --version` | Print the project version. |

The `--update` option is intentionally disabled. The application does not perform remote update checks or self-update operations.

## Tests

Run the standard-library test suite:

```powershell
python -m unittest discover -s tests -v
python -m py_compile bomber.py utils\provider.py utils\decorators.py
```

GitHub Actions runs these checks on Windows and Ubuntu across supported Python versions.

## Project history

TBomb was originally created by [TheSpeedX](https://github.com/TheSpeedX/TBomb) and contributors. The upstream repository was archived. This branch focuses on maintainability, Windows compatibility, local validation, and regression coverage; it does not claim to restore the archived third-party integrations.
