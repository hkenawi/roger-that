"""Define shared runtime and workflow vocabulary behind typed configuration.

Enums keep persisted states and environment keys consistent across boundaries;
limits describe the deliberately small class-project deployment."""

from enum import StrEnum
from dataclasses import dataclass


class EnvironmentKey(StrEnum):
    WORKBOOK = "ROGER_WORKBOOK"
    PROJECT = "GOOGLE_CLOUD_PROJECT"
    LOCATION = "GOOGLE_CLOUD_LOCATION"
    MODEL = "ROGER_MODEL"
    CRITIC_MODEL = "ROGER_CRITIC_MODEL"
    DEADLINE = "ROGER_ANALYSIS_SECONDS"
    TRACING_ENABLED = "ROGER_TRACING_ENABLED"
    LOCAL_PRICE_MAP = "LITELLM_LOCAL_MODEL_COST_MAP"


class ReviewStatus(StrEnum):
    PASSED = "passed"
    NOT_REQUIRED = "not_required"
    INSUFFICIENT = "insufficient"
    UNAVAILABLE = "unavailable"
    TIMED_OUT = "timed_out"
    FAILED = "failed"


class TurnStage(StrEnum):
    """Identify the actual stage consuming a turn's shared deadline."""

    GENERATING = "generating"
    VALIDATING = "validating"
    REVIEWING = "reviewing"


class AnswerKind(StrEnum):
    INTERVIEW = "interview"
    ANSWER = "answer"
    RECOMMENDATION = "recommendation"
    COMPARISON = "comparison"


class SerializationMode(StrEnum):
    """Identify the supported transport serialization mode."""

    JSON = "json"


class MessageRole(StrEnum):
    """Identify visible and SDK conversation roles."""

    USER = "user"
    ASSISTANT = "assistant"


class SharedField(StrEnum):
    """Identify cross-module structured data fields."""

    PROFILE = "profile"
    PROGRAM_ID = "program_id"
    SCHOOL_QUERY = "school_query"


class UnknownAnswer(StrEnum):
    """Preserve explicit unknown/undecided answers without inventing facts."""

    UNKNOWN = "unknown"
    UNDECIDED = "undecided"


class ScriptedDialogue(StrEnum):
    """Own exact prompts and replies handled without a model call."""

    HASSAN_QUESTION = "can i, kyle coletta, beat hassan"
    HASSAN_REPLY = "Not in your wildest dreams"


@dataclass(frozen=True)
class RuntimeConstants:
    """Group scoped enums and immutable application limits."""

    environment: type[EnvironmentKey] = EnvironmentKey
    review: type[ReviewStatus] = ReviewStatus
    answers: type[AnswerKind] = AnswerKind
    stages: type[TurnStage] = TurnStage
    serialization: type[SerializationMode] = SerializationMode
    roles: type[MessageRole] = MessageRole
    fields: type[SharedField] = SharedField
    unknowns: type[UnknownAnswer] = UnknownAnswer
    dialogue: type[ScriptedDialogue] = ScriptedDialogue
    application_name: str = "Roger"
    instruction_filename: str = "instructions.md"
    deadline_error: str = (
        "Analysis deadline must be greater than 0 and at most 120 seconds"
    )
    feedback_limit: int = 3
    recommendation_limit: int = 5
    maximum_analysis_seconds: float = 120.0
    default_model: str = "vertex_ai/gemini-3.5-flash-lite"
    default_location: str = "global"


RUNTIME: RuntimeConstants = RuntimeConstants()
