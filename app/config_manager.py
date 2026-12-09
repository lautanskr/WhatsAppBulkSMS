"""Persistence for configurable event settings."""

from __future__ import annotations

import json
from pathlib import Path

from app.models import EventConfig


class ConfigError(Exception):
    """Raised when event configuration cannot be read or saved."""


class ConfigManager:
    """Loads and saves EventConfig to a local JSON file."""

    def __init__(self, config_path: Path) -> None:
        self.config_path = Path(config_path)

    def load(self) -> EventConfig:
        """Load configuration from disk, returning defaults if missing."""
        if not self.config_path.exists():
            return EventConfig()
        try:
            raw = self.config_path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (OSError, json.JSONDecodeError) as exc:
            raise ConfigError(
                f"Unable to read event configuration file '{self.config_path}': {exc}"
            ) from exc
        if not isinstance(data, dict):
            return EventConfig()
        return EventConfig.from_dict(data)

    def save(self, config: EventConfig) -> None:
        """Persist EventConfig to disk as UTF-8 JSON."""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            payload = json.dumps(config.to_dict(), indent=2, ensure_ascii=False)
            self.config_path.write_text(payload, encoding="utf-8")
        except OSError as exc:
            raise ConfigError(
                f"Unable to save event configuration to '{self.config_path}': {exc}"
            ) from exc
