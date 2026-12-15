"""Legacy provider interface retained for compatibility.

The historical endpoint catalogue is data only. This maintenance branch
intentionally blocks all outbound dispatch.
"""
import json
import threading
import time
from pathlib import Path


class APIProvider:
    def __init__(self, cc, target, mode, delay=0):
        data_path = Path(__file__).resolve().parent.parent / "apidata.json"
        try:
            with data_path.open(encoding="utf-8") as stream:
                providers = json.load(stream)
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Unable to load local provider data: {exc}") from exc

        self.config = None
        self.cc = str(cc)
        self.target = str(target)
        self.mode = str(mode).lower()
        self.index = -1
        self.lock = threading.Lock()
        self.last_error = None
        self.delay = max(0.0, float(delay))
        self.status = True
        self.api_version = providers.get("version", "unknown")
        mode_providers = providers.get(self.mode, {})
        if not isinstance(mode_providers, dict):
            raise RuntimeError(f"Invalid provider configuration for mode: {self.mode}")
        self.api_providers = list(mode_providers.get(self.cc, []))
        if len(self.api_providers) < 10:
            self.api_providers.extend(mode_providers.get("multi", []))

    def format(self):
        if self.config is None:
            return
        config_dump = json.dumps(self.config)
        config_dump = config_dump.replace("{target}", self.target)
        config_dump = config_dump.replace("{cc}", self.cc)
        self.config = json.loads(config_dump)

    def select_api(self):
        if not self.api_providers:
            self.index = -1
            self.config = None
            return
        self.index = (self.index + 1) % len(self.api_providers)
        self.config = self.api_providers[self.index]
        self.format()

    def remove(self):
        if 0 <= self.index < len(self.api_providers):
            del self.api_providers[self.index]
            self.config = None
            self.index = min(self.index, len(self.api_providers) - 1)
            return True
        return False

    def request(self):
        """Fail closed: no HTTP client or remote endpoint is invoked."""
        raise RuntimeError(
            "Network dispatch is disabled in this maintenance branch."
        )

    def hit(self):
        if not self.status:
            return None
        try:
            if self.delay > 0:
                time.sleep(self.delay)
            with self.lock:
                return self.request()
        except Exception as exc:
            self.last_error = exc
            return False
