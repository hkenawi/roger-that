"""Share the real workbook across workflow tests without repeated parsing.

Only external model boundaries are controlled in fast tests; internal data and
session behavior run as ordinary application code."""

import pytest

from pathlib import Path

from src.recruiting_data import load_recruiting_data
from src.recruiting_data.models import RecruitingDataset


@pytest.fixture(scope="session")
def dataset() -> RecruitingDataset:
    """Load the unmodified project workbook once for deterministic tests."""
    return load_recruiting_data(
        Path("data/Rally-Recruiting-Complete-Test-Data.xlsx"),
    )
