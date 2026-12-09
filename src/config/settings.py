"""Read process configuration without connecting to external services.

Default paths resolve from the repository, not the launch directory. Vertex uses
Application Default Credentials locally or the Cloud Run service identity."""

import os

from pathlib import Path
from dotenv import load_dotenv
from dataclasses import dataclass

from src.config.constants import (
    RUNTIME,
    EnvironmentKey,
)


@dataclass(frozen=True)
class ApplicationSettings:
    """Own validated deployment settings; credentials stay in the environment."""

    workbook_path: Path
    model_name: str
    critic_model_name: str
    vertex_project: str | None
    vertex_location: str
    analysis_seconds: float
    tracing_enabled: bool

    @property
    def model_arguments(self) -> dict[str, str | int]:
        """Pass only the adapter settings needed by Vertex and LiteLLM."""
        arguments: dict[str, str | int] = {
            "vertex_location": self.vertex_location,
            "num_retries": 0,
        }
        if self.vertex_project:
            arguments["vertex_project"] = self.vertex_project
        return arguments


def load_settings() -> ApplicationSettings:
    """Read environment values and enforce the agreed analysis ceiling."""
    root: Path = Path(__file__).resolve().parents[2]
    load_dotenv(root / ".env", override=False)
    keys: type[EnvironmentKey] = RUNTIME.environment
    os.environ.setdefault(keys.LOCAL_PRICE_MAP, "True")
    model: str = os.getenv(keys.MODEL, RUNTIME.default_model)
    seconds: float = float(os.getenv(keys.DEADLINE, "120"))
    if not 0 < seconds <= RUNTIME.maximum_analysis_seconds:
        raise ValueError(RUNTIME.deadline_error)
    return ApplicationSettings(
        workbook_path=Path(
            os.getenv(
                keys.WORKBOOK,
                str(root / "data" / "Rally-Recruiting-Complete-Test-Data.xlsx"),
            )
        ),
        model_name=model,
        critic_model_name=os.getenv(keys.CRITIC_MODEL, model),
        vertex_project=os.getenv(keys.PROJECT),
        vertex_location=os.getenv(keys.LOCATION, RUNTIME.default_location),
        analysis_seconds=seconds,
        tracing_enabled=os.getenv(keys.TRACING_ENABLED, "true").lower()
        not in ("false", "0", "off"),
    )
