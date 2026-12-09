"""Record observable SDK model and tool decisions without capturing reasoning.

OpenInference supplies timed agent/model/tool spans; these stateless SDK hooks
add explicit request, selection, completion, and usage events to those spans."""

from openai.types.responses import ResponseFunctionToolCall
from agents import (
    Tool,
    Agent,
    RunHooks,
    ModelResponse,
    RunContextWrapper,
    TResponseInputItem,
)

from src.observability.constants import TRACE
from src.observability.tracing import record_event


class AgentTraceHooks[TContext](RunHooks[TContext]):
    """Observe SDK boundaries while leaving the framework-owned loop unchanged."""

    async def on_llm_start(
        self,
        context: RunContextWrapper[TContext],
        agent: Agent[TContext],
        system_prompt: str | None,
        input_items: list[TResponseInputItem],
    ) -> None:
        """Record the model request and input count, excluding all message content."""
        record_event(
            TRACE.events.MODEL_REQUESTED,
            {
                TRACE.attributes.ACTOR: agent.name,
                TRACE.attributes.INPUT_COUNT: len(input_items),
            },
        )

    async def on_llm_end(
        self,
        context: RunContextWrapper[TContext],
        agent: Agent[TContext],
        response: ModelResponse,
    ) -> None:
        """Record returned usage and each actual tool selection before execution."""
        record_event(
            TRACE.events.MODEL_COMPLETED,
            {
                TRACE.attributes.ACTOR: agent.name,
                TRACE.attributes.OUTPUT_COUNT: len(response.output),
                TRACE.attributes.INPUT_TOKENS: response.usage.input_tokens,
                TRACE.attributes.OUTPUT_TOKENS: response.usage.output_tokens,
                TRACE.attributes.TOTAL_TOKENS: response.usage.total_tokens,
            },
        )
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
        """Record framework execution start without copying tool arguments."""
        record_event(TRACE.events.TOOL_STARTED, {TRACE.attributes.TOOL_NAME: tool.name})

    async def on_tool_end(
        self,
        context: RunContextWrapper[TContext],
        agent: Agent[TContext],
        tool: Tool,
        result: object,
    ) -> None:
        """Record completion; semantic failures are marked by the tool boundary."""
        record_event(
            TRACE.events.TOOL_COMPLETED, {TRACE.attributes.TOOL_NAME: tool.name}
        )
