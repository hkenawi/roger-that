"""Expose local OpenTelemetry setup and application event boundaries.

Stdout export is independent of the user-facing tool-call display and initializes
only during application startup or an explicit instrumentation check."""

from src.observability.tracing import (
    trace_span,
    LocalTracing,
    record_event,
    configure_tracing,
)

__all__: list[str] = ["LocalTracing", "trace_span", "record_event", "configure_tracing"]
