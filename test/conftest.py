"""Share the real workbook across workflow tests without repeated parsing.

Only external model boundaries are controlled in fast tests; internal data and
session behavior run as ordinary application code."""

import pytest

from pathlib import Path
from agents import set_trace_processors

from src.recruiting_data import load_recruiting_data
from src.recruiting_data.models import RecruitingDataset


@pytest.fixture(autouse=True)
def disable_default_external_trace_export(
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
) -> None:
    """Keep fast tests offline; explicit model checks configure their own spans."""
    set_trace_processors([])
    if request.node.get_closest_marker("model_eval") is None:
        monkeypatch.setenv("ROGER_TRACING_ENABLED", "false")


@pytest.fixture(scope="session")
def dataset() -> RecruitingDataset:
    """Load the unmodified project workbook once for deterministic tests."""
    return load_recruiting_data(
        Path("data/Rally-Recruiting-Complete-Test-Data.xlsx"),
    )
