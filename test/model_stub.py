"""Control only the external SDK model boundary in deterministic workflow tests.

Real agents, tools, workbook data, memory, and review orchestration remain in
use. The provider stub emits ordinary Responses API messages or tool calls."""

import uuid
import asyncio

from collections.abc import AsyncIterator
from agents import (
    Model,
    Usage,
    ModelResponse,
)
from openai.types.responses import (
    ResponseOutputText,
    ResponseOutputMessage,
    ResponseFunctionToolCall,
)


class ScriptedModel(Model):
    """Own predetermined external provider results and an optional response delay."""

    def __init__(
        self,
        outputs: list[str | ResponseFunctionToolCall | Exception],
        delay: float = 0,
    ) -> None:
        """Keep an explicit finite response script; unexpected calls fail."""
        self.outputs: list[str | ResponseFunctionToolCall | Exception] = list(outputs)
        self.delay: float = delay
        self.calls: int = 0
        self.inputs: list[object] = []
        self.instructions: list[str | None] = []

    async def get_response(self, *args: object, **kwargs: object) -> ModelResponse:
        """Return one controlled provider response through the SDK interface."""
        self.calls += 1
        self.inputs.append(kwargs.get("input"))
        prompt: object = kwargs.get("system_instructions")
        self.instructions.append(prompt if isinstance(prompt, str) else None)
        await asyncio.sleep(self.delay)
        output: str | ResponseFunctionToolCall | Exception = self.outputs.pop(0)
        if isinstance(output, Exception):
            raise output
        item: ResponseOutputMessage | ResponseFunctionToolCall
        if isinstance(output, str):
            item = ResponseOutputMessage(
                id=uuid.uuid4().hex,
                role="assistant",
                type="message",
                content=[
                    ResponseOutputText(type="output_text", text=output, annotations=[])
                ],
                status="completed",
            )
        else:
            item = output
        return ModelResponse(output=[item], usage=Usage(requests=1), response_id=None)

    async def stream_response(
        self,
        *args: object,
        **kwargs: object,
    ) -> AsyncIterator[object]:
        """Reject streaming because this application uses completed turns only."""
        raise NotImplementedError("Streaming is outside this application")
        yield None
