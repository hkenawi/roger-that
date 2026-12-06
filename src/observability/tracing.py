"""Connect SDK agent/model/tool spans to optional Langfuse OpenTelemetry export.

Without credentials this module leaves a local no-op provider. Batch export runs
outside request completion; setup or exporter failures never block recruiting.
Default OpenAI export is removed because Gemini does not use an OpenAI key."""

import logging

from langfuse import Langfuse
from agents import set_trace_processors
from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor

from src.config import ApplicationSettings

LOGGER: logging.Logger = logging.getLogger(__name__)


def configure_tracing(settings: ApplicationSettings) -> Langfuse | None:
    """Install one optional batch exporter without requiring cloud credentials."""
    instrumentor: OpenAIAgentsInstrumentor = OpenAIAgentsInstrumentor()
    if instrumentor.is_instrumented_by_opentelemetry:
        instrumentor.uninstrument()
    set_trace_processors([])
    if not settings.tracing_enabled:
        return None
    try:
        client: Langfuse = Langfuse(timeout=2, flush_interval=2)
        instrumentor.instrument()
        return client
    except Exception:
        LOGGER.warning("Langfuse initialization unavailable; continuing without export")
        return None
