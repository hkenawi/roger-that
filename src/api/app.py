"""Compose FastAPI lifecycle resources, HTTP errors, and whitelisted UI assets.

Excel is loaded once during startup. One worker owns all anonymous sessions;
optional tracing exports in the background and never gates a chat response."""

import asyncio
import hashlib

from pathlib import Path
from fastapi import (
    FastAPI,
    Request,
)
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from fastapi.staticfiles import StaticFiles
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
)

from src.api.routes import ROUTER
from src.config.constants import RUNTIME
from src.observability import LocalTracing
from src.observability.constants import TRACE
from src.api.models import ApplicationResources
from src.observability import configure_tracing
from src.agents.runner import RecruitingTurnRunner
from src.recruiting_data import load_recruiting_data
from src.memory.store import (
    SessionBusy,
    SessionStore,
)
from src.observability import (
    trace_span,
    record_event,
)
from src.observability.http import HttpTraceMiddleware
from src.agents.critic.agent import create_critic_agent
from src.recruiting_data.models import RecruitingDataset
from src.config import (
    load_settings,
    ApplicationSettings,
)
from src.agents.generator.agent import create_generator_agent


def create_application(
    settings: ApplicationSettings | None = None,
    dataset: RecruitingDataset | None = None,
    runner: RecruitingTurnRunner | None = None,
) -> FastAPI:
    """Build the HTTP interface with optional controlled external-model seams."""
    configuration: ApplicationSettings = settings or load_settings()
    frontend: Path = Path(__file__).resolve().parents[1] / "frontend"
    cache_headers: dict[str, str] = {"Cache-Control": "no-store"}

    @asynccontextmanager
    async def manage_lifecycle(application: FastAPI) -> AsyncIterator[None]:
        """Load process-owned data once and drain optional traces on shutdown."""
        tracing_client: LocalTracing | None = configure_tracing(configuration)
        try:
            with trace_span(TRACE.spans.STARTUP):
                shared_data: RecruitingDataset = dataset or load_recruiting_data(
                    configuration.workbook_path,
                )
                turn_runner: RecruitingTurnRunner = runner or RecruitingTurnRunner(
                    create_generator_agent(configuration),
                    create_critic_agent(configuration),
                    fallback_critic=(
                        create_critic_agent(configuration, use_generator_model=True)
                        if configuration.critic_model_name != configuration.model_name
                        else None
                    ),
                    analysis_seconds=configuration.analysis_seconds,
                )
                application.state.resources = ApplicationResources(
                    shared_data,
                    SessionStore(),
                    turn_runner,
                )
                record_event(
                    TRACE.events.DATA_READY,
                    {
                        TRACE.attributes.RECORD_COUNT: sum(shared_data.counts.values()),
                        TRACE.attributes.PROGRAM_COUNT: len(shared_data.programs),
                        TRACE.attributes.PLAYER_COUNT: len(shared_data.players),
                    },
                )
                record_event(TRACE.events.READY)
            yield
        finally:
            with trace_span(TRACE.spans.SHUTDOWN):
                record_event(TRACE.events.STOPPING)
            if tracing_client is not None:
                await asyncio.to_thread(tracing_client.close)

    application: FastAPI = FastAPI(
        title=RUNTIME.application_name, lifespan=manage_lifecycle
    )
    application.add_middleware(HttpTraceMiddleware)
    application.include_router(ROUTER)
    application.mount(
        "/assets",
        StaticFiles(directory=frontend / "assets"),
        name="assets",
    )

    @application.exception_handler(KeyError)
    async def report_missing_session(request: Request, error: KeyError) -> JSONResponse:
        """Report lost sessions explicitly after restarts or unknown identifiers."""
        return JSONResponse(
            status_code=404,
            content={
                "detail": "Session not found. The backend may have restarted. Start a new session.",
            },
        )

    @application.exception_handler(SessionBusy)
    async def report_busy_session(request: Request, error: SessionBusy) -> JSONResponse:
        """Reject conflicting mutations while a turn owns the session."""
        return JSONResponse(
            status_code=409,
            content={
                "detail": "Roger is still working on this session. Wait for it to finish.",
            },
        )

    @application.exception_handler(ValueError)
    async def report_invalid_update(
        request: Request, error: ValueError
    ) -> JSONResponse:
        """Return actionable validation failure without modifying saved state."""
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @application.get("/health")
    async def read_health() -> dict[str, str]:
        """Confirm process readiness after the workbook lifecycle has completed."""
        return {"status": "ok"}

    @application.get("/", response_class=HTMLResponse)
    async def read_frontend() -> HTMLResponse:
        """Serve HTML with content-versioned assets to prevent stale-script mismatches."""
        content: str = (frontend / "index.html").read_text()
        for asset in frontend.iterdir():
            if asset.suffix in (".js", ".css"):
                version: str = hashlib.sha256(asset.read_bytes()).hexdigest()[:12]
                content = content.replace(
                    f'"/{asset.name}"',
                    f'"/{asset.name}?v={version}"',
                )
        return HTMLResponse(content, headers=cache_headers)

    @application.get("/styles.css", response_class=FileResponse)
    async def read_styles() -> FileResponse:
        """Serve only the intended stylesheet asset."""
        return FileResponse(
            frontend / "styles.css", media_type="text/css", headers=cache_headers
        )

    @application.get("/app.js", response_class=FileResponse)
    async def read_javascript() -> FileResponse:
        """Serve only the intended browser script asset."""
        return FileResponse(
            frontend / "app.js", media_type="text/javascript", headers=cache_headers
        )

    return application
