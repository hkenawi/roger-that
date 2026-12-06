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
    PUBLIC_KEY = "LANGFUSE_PUBLIC_KEY"
    SECRET_KEY = "LANGFUSE_SECRET_KEY"
    BASE_URL = "LANGFUSE_BASE_URL"


class ReviewStatus(StrEnum):
    PASSED = "passed"
    NOT_REQUIRED = "not_required"
    INSUFFICIENT = "insufficient"
    UNAVAILABLE = "unavailable"
    TIMED_OUT = "timed_out"
    FAILED = "failed"


class AnswerKind(StrEnum):
    INTERVIEW = "interview"
    ANSWER = "answer"
    RECOMMENDATION = "recommendation"
    COMPARISON = "comparison"
    INTRODUCTION = "introduction"


@dataclass(frozen=True)
class RuntimeConstants:
    """Group scoped enums and immutable application limits."""

    environment: type[EnvironmentKey] = EnvironmentKey
    review: type[ReviewStatus] = ReviewStatus
    answers: type[AnswerKind] = AnswerKind
    feedback_limit: int = 3
    recommendation_limit: int = 5
    maximum_analysis_seconds: float = 120.0
    default_model: str = "vertex_ai/gemini-3.5-flash-lite"
    default_location: str = "global"


RUNTIME: RuntimeConstants = RuntimeConstants()
