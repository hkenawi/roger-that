"""Expose deployment settings without initializing models or loading data."""

from src.config.settings import (
    load_settings,
    ApplicationSettings,
)

__all__: list[str] = ["load_settings", "ApplicationSettings"]
