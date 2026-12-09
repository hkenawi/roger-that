"""Own shared span, event, and attribute names for Roger's local traces.

Stable scoped names let request, agent, tool, and state instrumentation correlate
without exposing request content or coupling business code to an exporter."""

from enum import StrEnum
from dataclasses import dataclass


class TraceSpan(StrEnum):
    STARTUP = "application.startup"
    SHUTDOWN = "application.shutdown"
    HTTP = "http.request"
    DATA_LOAD = "data.load"
    DATA_COLLECTION = "data.collection.load"
    SESSION_CREATE = "session.create"
    SESSION_RESTORE = "session.restore"
    OPERATION = "session.operation"
    PROFILE_UPDATE = "profile.update"
    SHORTLIST_DETAILS = "shortlist.details"
    SHORTLIST_SAVE = "shortlist.save"
    SHORTLIST_REMOVE = "shortlist.remove"
    TURN = "roger.turn"
    GENERATE = "roger.generate"
    VALIDATE = "roger.validate"
    REVIEW = "roger.review"
    FIND_PROGRAMS = "programs.find"
    READ_EVIDENCE = "program.evidence"
    COMPARE = "program.compare"
    ATHLETIC_FIT = "athletic.fit"
    OPPORTUNITY = "opportunity.calculate"


class TraceEvent(StrEnum):
    READY = "application.ready"
    STOPPING = "application.stopping"
    DATA_READY = "data.ready"
    REQUEST_RECEIVED = "request.received"
    REQUEST_PREPARED = "request.prepared"
    REQUEST_REJECTED = "request.rejected"
    REQUEST_FAILED = "request.failed"
    RESPONSE_STARTED = "response.started"
    RESPONSE_SENT = "response.sent"
    RESPONSE_PUBLISHED = "response.published"
    SESSION_CREATED = "session.created"
    SESSION_RESTORED = "session.restored"
    SESSION_MISSING = "session.missing"
    SESSION_BUSY = "session.busy"
    OPERATION_ACQUIRED = "session.operation.acquired"
    OPERATION_RELEASED = "session.operation.released"
    PROFILE_CONTEXT = "profile.context.loaded"
    PROFILE_UPDATED = "profile.updated"
    ANALYSIS_STALE = "analysis.stale"
    SHORTLIST_SAVED = "shortlist.saved"
    SHORTLIST_REMOVED = "shortlist.removed"
    MODEL_REQUESTED = "model.requested"
    MODEL_COMPLETED = "model.completed"
    TOOL_SELECTED = "tool.selected"
    TOOL_STARTED = "tool.started"
    TOOL_COMPLETED = "tool.completed"
    TOOL_FAILED = "tool.failed"
    CANDIDATE_GENERATED = "candidate.generated"
    CANDIDATE_VALIDATED = "candidate.validated"
    CANDIDATE_REJECTED = "candidate.rejected"
    CRITIC_STARTED = "critic.started"
    CRITIC_PASSED = "critic.passed"
    CRITIC_INSUFFICIENT = "critic.insufficient"
    CRITIC_SKIPPED = "critic.skipped"
    CRITIC_FAILED = "critic.failed"
    CRITIC_FALLBACK = "critic.fallback"
    REVISION_REQUESTED = "revision.requested"
    REVISION_LIMIT = "revision.limit_reached"
    TIMED_OUT = "turn.timed_out"
    CANCELLED = "operation.cancelled"
    FAILED = "operation.failed"
    FIT_EVALUATED = "athletic.fit.evaluated"
    SCORE_CALCULATED = "opportunity.calculated"
    SCORE_UNAVAILABLE = "opportunity.unavailable"


class TraceAttribute(StrEnum):
    SERVICE = "service.name"
    SESSION = "roger.session.id"
    ERROR_TYPE = "roger.error_type"
    HTTP_METHOD = "http.request.method"
    HTTP_ROUTE = "http.route"
    HTTP_STATUS = "http.response.status_code"
    STATUS = "roger.review_status"
    STAGE = "roger.stage"
    REVIEWS = "roger.reviews"
    REVISIONS = "roger.feedback_returns"
    ITERATION = "roger.iteration"
    ACTOR = "roger.agent"
    MODEL = "roger.model"
    INPUT_COUNT = "roger.input_item_count"
    MESSAGE_COUNT = "roger.message_count"
    CHARACTER_COUNT = "roger.character_count"
    OUTPUT_COUNT = "roger.output_item_count"
    TOOL_NAME = "gen_ai.tool.name"
    TOOL_CALL_ID = "roger.tool_call_id"
    TOOL_COUNT = "roger.tool_count"
    TOOL_SUCCEEDED = "roger.tool_succeeded"
    FIELDS = "roger.changed_fields"
    MISSING_FIELDS = "roger.missing_fields"
    ANALYSIS_STALE = "roger.analysis_stale"
    COLLECTION = "roger.collection"
    RECORD_COUNT = "roger.record_count"
    PROGRAM_COUNT = "roger.program_count"
    PLAYER_COUNT = "roger.player_count"
    OFFSET = "roger.offset"
    DIRECT_LOOKUP = "roger.direct_lookup"
    EXCLUDED_COUNT = "roger.excluded_count"
    UNKNOWN_COUNT = "roger.unknown_count"
    TEMPORARY = "roger.temporary"
    DISCIPLINE = "roger.discipline"
    SCORE_AVAILABLE = "roger.score_available"
    ATHLETIC_PRIORITY = "roger.athletic_priority"
    FIT_ELIGIBLE = "roger.fit_eligible"
    DEVELOPMENT_COUNT = "roger.development_count"
    ALGORITHM_VERSION = "roger.algorithm_version"
    REASON_COUNT = "roger.reason_count"
    SUFFICIENT = "roger.sufficient"
    INPUT_TOKENS = "llm.token_count.prompt"
    OUTPUT_TOKENS = "llm.token_count.completion"
    TOTAL_TOKENS = "llm.token_count.total"


@dataclass(frozen=True)
class TraceConfiguration:
    """Group the local trace vocabulary and bounded exporter settings."""

    spans: type[TraceSpan] = TraceSpan
    events: type[TraceEvent] = TraceEvent
    attributes: type[TraceAttribute] = TraceAttribute
    batch_delay_ms: int = 500
    flush_timeout_ms: int = 2000
    trace_header: str = "x-trace-id"
    generator_workflow: str = "Roger generator"
    critic_workflow: str = "Roger critic"


TRACE: TraceConfiguration = TraceConfiguration()
