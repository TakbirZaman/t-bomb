"""Legacy provider interface retained for compatibility.

Network dispatch is intentionally disabled in this maintenance fork.
"""
import json
import threading
import time
from pathlib import Path


class APIProvider:
    api_providers = []
    delay = 0
    status = True

    def __init__(self, cc, target, mode, delay=0):
        data_path = Path(__file__).resolve().parent.parent / "apidata.json"
        try:
            with data_path.open(encoding="utf-8") as stream:
                providers = json.load(stream)
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Unable to load local provider data: {exc}") from exc

        self.config = None
        self.cc = cc
        self.target = target
        self.mode = mode
        self.index = 0
        self.lock = threading.Lock()
        self.last_error = None
        self.api_version = providers.get("version", "unknown")
        APIProvider.delay = delay
        mode_providers = providers.get(mode.lower(), {})
        APIProvider.api_providers = list(mode_providers.get(cc, []))
        if len(APIProvider.api_providers) < 10:
            APIProvider.api_providers += list(mode_providers.get("multi", []))

    def format(self):
        config_dump = json.dumps(self.config)
        config_dump = config_dump.replace("{target}", self.target)
        config_dump = config_dump.replace("{cc}", self.cc)
        self.config = json.loads(config_dump)

    def select_api(self):
        if not APIProvider.api_providers:
            self.index = -1
            self.config = None
            return
        self.index = (self.index + 1) % len(APIProvider.api_providers)
        self.config = APIProvider.api_providers[self.index]
        self.format()

    def remove(self):
        if 0 <= self.index < len(APIProvider.api_providers):
            del APIProvider.api_providers[self.index]
            return True
        return False

    def request(self):
        raise RuntimeError(
            "Network dispatch is disabled. Use the local dry-run interface."
        )

    def hit(self):
        if not APIProvider.status:
            return None
        try:
            if APIProvider.delay > 0:
                time.sleep(APIProvider.delay)
            with self.lock:
                return self.request()
        except Exception as exc:
            self.last_error = exc
            return False
