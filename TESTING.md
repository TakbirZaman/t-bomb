# Testing guide

The project has a local validation path and a cross-platform CI suite.

## Local checks

Run these from the repository root after activating the virtual environment:

```powershell
python -m py_compile bomber.py utils\provider.py utils\decorators.py
python -m unittest discover -s tests -v
python bomber.py --check
python bomber.py --dry-run
```

## Continuous integration

The GitHub Actions workflow tests Windows and Ubuntu with Python 3.10, 3.11, 3.12, 3.13, and 3.14. It installs only the runtime dependency, compiles the Python modules, runs the regression suite, validates local JSON data and the network-dispatch guard, and launches the local-only dry-run.

## Interpreting results

- A passing `--check` confirms local files load and the provider dispatch guard is active.
- A passing dry-run confirms the CLI can start its local simulation.
- Neither result means an SMS, call, or email was sent.
- Delivery testing for a future legitimate messaging integration must use a provider sandbox or a recipient who has explicitly opted in.
