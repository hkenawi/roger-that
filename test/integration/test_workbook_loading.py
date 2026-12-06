"""Exercise the public workbook importer against the supplied source snapshot.

These checks protect joins and provenance that would be lost by a values-only
import, without depending on the importer's internal extraction helpers."""

from pathlib import Path

from src.recruiting_data import load_recruiting_data
from src.recruiting_data.models import (
    ProgramRecord,
    RecruitingDataset,
)


def test_load_workbook_preserves_rosters_sources_and_shared_teams() -> None:
    """Load the complete snapshot and retain its important identity distinctions."""
    dataset: RecruitingDataset = load_recruiting_data(
        Path("data/Rally-Recruiting-Complete-Test-Data.xlsx"),
    )
    assert dataset.counts == {
        "Colleges": 403,
        "Teams": 589,
        "Players": 5664,
        "Coaches": 1285,
        "Majors": 73829,
        "Academic Rankings": 7189,
        "ITA Player Rankings": 70,
    }
    assert "required fees" in dataset.metadata["Colleges"]["E1"]
    assert sum(bool(rank.source_url) for rank in dataset.academic_rankings) == 7155
    assert sum(player.singles_generated for player in dataset.players) == 1317
    assert sum(player.doubles_generated for player in dataset.players) == 2154
    shared_programs: list[ProgramRecord] = [
        program
        for program in dataset.programs.values()
        if program.college == "Claremont-Mudd-Scripps Colleges"
    ]
    assert len(shared_programs) == 2
    assert all(len(program.institution_ids) == 3 for program in shared_programs)
    assert not dataset.unresolved_references
    assert sum(len(coach.program_ids) for coach in dataset.coaches) == 1436
    assert all(rank.player_id for rank in dataset.player_rankings)
    assert all(
        rank.institution_id is None
        for rank in dataset.academic_rankings
        if rank.campus == "Member unspecified"
    )
