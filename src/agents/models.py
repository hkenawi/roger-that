"""Define structured generator candidates, holistic verdicts, and public outcomes.

Rejected candidates and critic feedback stay internal. The public turn result
contains only an accepted candidate or an honest failure status, plus completed
tool calls for inspection rather than model reasoning."""

import re

from pydantic import (
    Field,
    BaseModel,
    field_validator,
)

from src.config.constants import RUNTIME
from src.memory.models import ToolCallRecord
from src.config.constants import (
    TurnStage,
    AnswerKind,
    ReviewStatus,
)


class AgentCandidate(BaseModel):
    """Describe one proposed answer before validation and substantive review."""

    kind: AnswerKind
    message: str
    program_ids: list[str] = Field(default_factory=list)

    @field_validator("message")
    @classmethod
    def remove_response_em_dashes(cls, message: str) -> str:
        """Replace em dashes with commas before review, publication, and storage.

        This output-validation hook applies to every candidate kind while leaving
        user messages, tool evidence, and ordinary hyphenated words unchanged."""
        return re.sub(r"[ \t]*—+[ \t]*", ", ", message)


class CriticVerdict(BaseModel):
    """Return a holistic sufficiency judgment and concise actionable feedback."""

    sufficient: bool
    feedback: str


class TurnOutcome(BaseModel):
    """Expose the completed turn without rejected candidates or critic narratives."""

    message: str
    review_status: ReviewStatus
    candidate: AgentCandidate | None = None
    last_stage: TurnStage = RUNTIME.stages.GENERATING
    reviews: int = 0
    feedback_returns: int = 0
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
