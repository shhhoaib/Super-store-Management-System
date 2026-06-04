import json
import threading
from pathlib import Path

DEFAULT_CONFIG = {
    "store_name": "My Superstore",
    "store_address": "123 Main Street, City",
    "store_phone": "+92 300 0000000",
    "store_email": "",
    "tax_rate": 0.0,
    "theme": "dark",
    "accent_color": "#2D9CDB",
    "font_size": "medium",
    "currency_symbol": "Rs.",
    "currency_format": "{symbol} {amount:,.2f}",
    "receipt_footer": "Thank you! Come again.",
    "receipt_message": "",
    "store_logo_path": "",
    "low_stock_alert": True,
    "db_path": "data/superstore.db",
    "version": "1.0.0",
    "app_name": "SuperStore Manager",
}


class ConfigManager:
    def __init__(self, config_path: str = "data/settings.json"):
        self._lock = threading.RLock()
        self._config_path = Path(config_path)
        self._config = {}
        self._load()

    def _load(self):
        with self._lock:
            merged = dict(DEFAULT_CONFIG)
            if self._config_path.exists():
                try:
                    with open(self._config_path, "r") as f:
                        user = json.load(f)
                    merged.update(user)
                except (json.JSONDecodeError, OSError):
                    pass
            self._config = merged
            self._save()

    def _save(self):
        with self._lock:
            with open(self._config_path, "w") as f:
                json.dump(self._config, f, indent=2)

    def get(self, key: str, default=None):
        with self._lock:
            return self._config.get(key, default)

    def set(self, key: str, value):
        with self._lock:
            self._config[key] = value
            self._save()

    def get_all(self) -> dict:
        with self._lock:
            return dict(self._config)

    def update(self, data: dict):
        with self._lock:
            self._config.update(data)
            self._save()

    def format_currency(self, amount: float) -> str:
        fmt = self.get("currency_format", "{symbol} {amount:,.2f}")
        symbol = self.get("currency_symbol", "Rs.")
        return fmt.format(symbol=symbol, amount=amount)

    def reset_to_defaults(self):
        with self._lock:
            self._config = dict(DEFAULT_CONFIG)
            self._save()
