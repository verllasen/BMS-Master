import json
import os
import time

DEFAULT_SETTINGS = {
    "poll_interval": 2.0,
    "temperature_unit": "C",
    "theme": "dark",
    "chemistry": "lifepo4",
    "expected_cells": 16,
    "cell_overvoltage": 3.65,
    "cell_undervoltage": 2.50,
    "pack_overvoltage": 58.4,
    "pack_undervoltage": 40.0,
    "temp_high": 55.0,
    "temp_low": -10.0,
    "over_current": 100.0,
    "soc_low": 20,
    "alarms_enabled": True,
    "logging_enabled": True,
    "auto_reconnect": True,
    "send_wake_frame": False,
    "last_device": "",
}

CHEMISTRY_PRESETS = {
    "lifepo4": {"full": 3.65, "empty": 2.50, "nominal": 3.20, "pack_full": 58.4},
    "li-ion": {"full": 4.20, "empty": 3.00, "nominal": 3.70, "pack_full": 50.4},
    "li-poly": {"full": 4.20, "empty": 3.00, "nominal": 3.70, "pack_full": 50.4},
    "lto": {"full": 2.80, "empty": 1.50, "nominal": 2.40, "pack_full": 22.4},
}


class Store:
    def __init__(self, folder):
        self.folder = folder
        self.settings_path = os.path.join(folder, "settings.json")
        self.history_path = os.path.join(folder, "history.json")
        self.settings = dict(DEFAULT_SETTINGS)
        self.history = []
        self.load()

    def load(self):
        try:
            if os.path.exists(self.settings_path):
                with open(self.settings_path, "r", encoding="utf-8") as handle:
                    loaded = json.load(handle)
                self.settings.update(loaded)
        except Exception:
            pass
        try:
            if os.path.exists(self.history_path):
                with open(self.history_path, "r", encoding="utf-8") as handle:
                    self.history = json.load(handle)
        except Exception:
            self.history = []

    def save_settings(self):
        try:
            os.makedirs(self.folder, exist_ok=True)
            with open(self.settings_path, "w", encoding="utf-8") as handle:
                json.dump(self.settings, handle, indent=2)
        except Exception:
            pass

    def save_history(self):
        try:
            os.makedirs(self.folder, exist_ok=True)
            with open(self.history_path, "w", encoding="utf-8") as handle:
                json.dump(self.history[-2000:], handle)
        except Exception:
            pass

    def get(self, key, default=None):
        return self.settings.get(key, DEFAULT_SETTINGS.get(key, default))

    def set(self, key, value):
        self.settings[key] = value
        self.save_settings()

    def add_history(self, sample):
        sample["t"] = time.time()
        self.history.append(sample)
        if len(self.history) > 2000:
            self.history = self.history[-2000:]

    def clear_history(self):
        self.history = []
        self.save_history()
