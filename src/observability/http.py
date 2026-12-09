"""Trace incoming ASGI requests through actual response delivery.

Pure ASGI middleware preserves async parent context and observes final response
body delivery. Route templates replace raw URLs so session IDs and query strings
never enter traces. W3C trace context is accepted and a trace ID is returned."""

from starlette.routing import Route
from opentelemetry.propagate import extract
from opentelemetry.trace import (
    Status,
    SpanKind,
    StatusCode,
)
from starlette.datastructures import (
    Headers,
    MutableHeaders,
)
from starlette.types import (
    Send,
    Scope,
    ASGIApp,
    Message,
    Receive,
)

from src.observability.constants import TRACE
from src.observability.tracing import (
    trace_span,
    record_event,
)


class HttpTraceMiddleware:
    """Own the server span and lifecycle events for one HTTP request."""

    def __init__(self, app: ASGIApp) -> None:
        """Keep only the downstream ASGI application."""
        self.app: ASGIApp = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Trace validation, handling, errors, and completion without logging bodies."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        with trace_span(
            TRACE.spans.HTTP,
            {TRACE.attributes.HTTP_METHOD: scope["method"]},
            kind=SpanKind.SERVER,
            context=extract(Headers(scope=scope)),
        ) as span:
            record_event(TRACE.events.REQUEST_RECEIVED)

            async def send_traced(message: Message) -> None:
                """Observe response headers and the final body frame as sent."""
                if message["type"] == "http.response.start":
                    status: int = message["status"]
                    span.set_attribute(TRACE.attributes.HTTP_STATUS, status)
                    if status >= 400:
                        span.set_status(Status(StatusCode.ERROR))
                        record_event(
                            TRACE.events.REQUEST_REJECTED,
                            {TRACE.attributes.HTTP_STATUS: status},
                        )
                    headers: MutableHeaders = MutableHeaders(scope=message)
                    if span.get_span_context().is_valid:
                        headers[TRACE.trace_header] = format(
                            span.get_span_context().trace_id, "032x"
                        )
                    await send(message)
                    record_event(TRACE.events.RESPONSE_STARTED)
                else:
                    await send(message)
                    if message["type"] == "http.response.body" and not message.get(
                        "more_body", False
                    ):
                        record_event(TRACE.events.RESPONSE_SENT)

            try:
                await self.app(scope, receive, send_traced)
            except Exception as error:
                span.set_attribute(TRACE.attributes.HTTP_STATUS, 500)
                record_event(
                    TRACE.events.REQUEST_FAILED,
                    {TRACE.attributes.ERROR_TYPE: type(error).__name__},
                )
                raise
            finally:
                route: object = scope.get("route")
                template: str = route.path if isinstance(route, Route) else "unmatched"
                span.set_attribute(TRACE.attributes.HTTP_ROUTE, template)
                span.update_name(f"HTTP {scope['method']} {template}")
