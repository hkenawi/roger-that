"""Configure optional developer traces separately from visible agent activity."""

from src.observability.tracing import configure_tracing

__all__: list[str] = ["configure_tracing"]
