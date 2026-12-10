"""Export focused OpenTelemetry workflow spans as JSON lines to stdout.

One provider owns a background batch exporter for the process. SDK instrumentation
uses the same explicitly supplied provider. Global auto-instrumentation remains
disabled. Tool arguments and concise critic feedback are intentional debug data.
No network exporter or Langfuse client is initialized;
export failures never gate a request, and lifecycle flushing is bounded."""

import sys
import json
import asyncio
import hashlib
import logging

from typing import cast
from pydantic import JsonValue
from dataclasses import dataclass
from contextlib import contextmanager
from agents import set_trace_processors
from opentelemetry.context import Context
from opentelemetry import trace as telemetry
from collections.abc import (
    Mapping,
    Iterator,
)
from opentelemetry.sdk.resources import Resource
from opentelemetry.util.types import AttributeValue
from openinference.instrumentation import TraceConfig
from opentelemetry.sdk.trace import (
    ReadableSpan,
    TracerProvider,
)
from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
)
from opentelemetry.trace import (
    Span,
    Status,
    SpanKind,
    StatusCode,
    NonRecordingSpan,
    INVALID_SPAN_CONTEXT,
)

from src.config.constants import RUNTIME
from src.config import ApplicationSettings
from src.observability.constants import (
    TRACE,
    TraceSpan,
    TraceEvent,
)

LOGGER: logging.Logger = logging.getLogger(__name__)
TRACER: telemetry.Tracer = telemetry.NoOpTracerProvider().get_tracer(TRACE.tracer_name)
_provider: TracerProvider | None = None


def _filter_attributes(value: JsonValue) -> dict[str, JsonValue]:
    """Allow focused metadata, tool arguments, critic feedback, and token usage."""
    if not isinstance(value, dict):
        return {}
    return {
        key: item
        for key, item in value.items()
        if key in TRACE.retained_attributes
        or key.startswith(("llm.token_count.", "telemetry.sdk."))
        or key
        in (
            TRACE.attributes.SERVICE,
            TRACE.attributes.TOOL_NAME,
            "openinference.span.kind",
            "llm.model_name",
            "tool.name",
            "session.id",
            "exception.type",
        )
    }


def format_trace_span(span: ReadableSpan) -> str:
    """Print one span, excluding full messages, tool results, and exception text."""
    payload: dict[str, JsonValue] = cast(
        dict[str, JsonValue], json.loads(span.to_json(indent=None))
    )
    payload["attributes"] = _filter_attributes(payload.get("attributes"))
    events: JsonValue = payload.get("events")
    if isinstance(events, list):
        for event in events:
            if isinstance(event, dict):
                event["attributes"] = _filter_attributes(event.get("attributes"))
    status: JsonValue = payload.get("status")
    if isinstance(status, dict):
        status.pop("description", None)
    resource: JsonValue = payload.get("resource")
    if isinstance(resource, dict):
        resource["attributes"] = _filter_attributes(resource.get("attributes"))
    return json.dumps(payload, ensure_ascii=False) + "\n"


@dataclass
class LocalTracing:
    """Own lifecycle cleanup without shutting down the process-global provider."""

    provider: TracerProvider
    instrumentor: OpenAIAgentsInstrumentor

    def close(self) -> None:
        """Drain stdout outside requests and detach SDK hooks at application shutdown."""
        try:
            self.provider.force_flush(timeout_millis=TRACE.flush_timeout_ms)
            self.instrumentor.uninstrument()
            set_trace_processors([])
        except Exception as error:
            LOGGER.warning("Trace cleanup unavailable: %s", type(error).__name__)


def configure_tracing(settings: ApplicationSettings) -> LocalTracing | None:
    """Install stdout export and SDK spans independently of external credentials."""
    global _provider, TRACER
    instrumentor: OpenAIAgentsInstrumentor = OpenAIAgentsInstrumentor()
    if instrumentor.is_instrumented_by_opentelemetry:
        instrumentor.uninstrument()
    set_trace_processors([])
    if not settings.tracing_enabled:
        TRACER = telemetry.NoOpTracerProvider().get_tracer(TRACE.tracer_name)
        return None
    try:
        if _provider is None:
            _provider = TracerProvider(
                resource=Resource.create(
                    {
                        TRACE.attributes.SERVICE: RUNTIME.application_name.lower(),
                    }
                )
            )
            _provider.add_span_processor(
                BatchSpanProcessor(
                    ConsoleSpanExporter(
                        out=sys.__stdout__ or sys.stdout, formatter=format_trace_span
                    ),
                    schedule_delay_millis=TRACE.batch_delay_ms,
                )
            )
        TRACER = _provider.get_tracer(TRACE.tracer_name)
        instrumentor.instrument(
            tracer_provider=_provider,
            config=TraceConfig(
                hide_inputs=True,
                hide_outputs=True,
                hide_llm_invocation_parameters=True,
                hide_llm_tools=True,
                hide_input_messages=True,
                hide_output_messages=True,
            ),
        )
        return LocalTracing(_provider, instrumentor)
    except Exception as error:
        LOGGER.warning("Local tracing unavailable: %s", type(error).__name__)
        return None


def trace_session_key(session_id: str) -> str:
    """Correlate sessions without exporting the browser's bearer identifier."""
    return hashlib.sha256(session_id.encode()).hexdigest()[:16]


def record_event(
    name: TraceEvent, attributes: Mapping[str, AttributeValue] | None = None
) -> None:
    """Attach an observable application event to its active span."""
    if name in TRACE.retained_events:
        telemetry.get_current_span().add_event(name, attributes=attributes)


@contextmanager
def trace_span(
    name: TraceSpan | str,
    attributes: Mapping[str, AttributeValue] | None = None,
    kind: SpanKind = SpanKind.INTERNAL,
    context: Context | None = None,
) -> Iterator[Span]:
    """Time an operation, recording error types and cancellation without payloads."""
    if name not in TRACE.retained_spans:
        yield NonRecordingSpan(INVALID_SPAN_CONTEXT)
        return
    with TRACER.start_as_current_span(
        name,
        attributes=attributes,
        kind=kind,
        context=context,
        record_exception=False,
        set_status_on_exception=False,
    ) as span:
        try:
            yield span
        except BaseException as error:
            span.set_status(Status(StatusCode.ERROR))
            span.set_attribute(TRACE.attributes.ERROR_TYPE, type(error).__name__)
            record_event(
                TRACE.events.CANCELLED
                if isinstance(error, asyncio.CancelledError)
                else TRACE.events.FAILED,
                {TRACE.attributes.ERROR_TYPE: type(error).__name__},
            )
            raise
