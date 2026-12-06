"""Define structured generator candidates, holistic verdicts, and public outcomes.

Rejected candidates and critic feedback stay internal. The public turn result
contains only an accepted candidate or an honest failure status, plus completed
tool calls for inspection rather than model reasoning."""

from pydantic import (
    Field,
    BaseModel,
)

from src.config.constants import (
    AnswerKind,
    ReviewStatus,
)
from src.memory.models import (
    ToolCallRecord,
    IntroductionDraft,
)


class AgentCandidate(BaseModel):
    """Describe one proposed answer before validation and substantive review."""

    kind: AnswerKind
    message: str
    program_ids: list[str] = Field(default_factory=list)
    introduction: IntroductionDraft | None = None


class CriticVerdict(BaseModel):
    """Return a holistic sufficiency judgment and concise actionable feedback."""

    sufficient: bool
    feedback: str


class TurnOutcome(BaseModel):
    """Expose the completed turn without rejected drafts or critic narratives."""

    message: str
    review_status: ReviewStatus
    candidate: AgentCandidate | None = None
    reviews: int = 0
    feedback_returns: int = 0
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
