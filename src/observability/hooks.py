"""Attach model tool selections and invocation arguments to SDK spans.

The SDK supplies agent/model/tool timing and token usage. Hooks retain only
observable selections plus actual call IDs/arguments, without duplicating span
start/end events or exporting messages and private reasoning."""

from agents.tool_context import ToolContext
from opentelemetry import trace as telemetry
from openai.types.responses import ResponseFunctionToolCall
from agents import (
    Tool,
    Agent,
    RunHooks,
    ModelResponse,
    RunContextWrapper,
)

from src.observability.constants import TRACE
from src.observability.tracing import record_event


class AgentTraceHooks[TContext](RunHooks[TContext]):
    """Enrich SDK spans while leaving execution and model decisions unchanged."""

    async def on_llm_end(
        self,
        context: RunContextWrapper[TContext],
        agent: Agent[TContext],
        response: ModelResponse,
    ) -> None:
        """Record each actual model-emitted selection without message content."""
        for item in response.output:
            if isinstance(item, ResponseFunctionToolCall):
                record_event(
                    TRACE.events.TOOL_SELECTED,
                    {
                        TRACE.attributes.TOOL_NAME: item.name,
                        TRACE.attributes.TOOL_CALL_ID: item.call_id,
                    },
                )

    async def on_tool_start(
        self,
        context: RunContextWrapper[TContext],
        agent: Agent[TContext],
        tool: Tool,
    ) -> None:
        """Record invocation arguments and call IDs at the SDK execution boundary."""
        if isinstance(context, ToolContext):
            span: telemetry.Span = telemetry.get_current_span()
            span.set_attribute(TRACE.attributes.TOOL_CALL_ID, context.tool_call_id)
            span.set_attribute(TRACE.attributes.TOOL_ARGUMENTS, context.tool_arguments)
