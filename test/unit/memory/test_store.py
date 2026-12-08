"""Verify the public session boundary preserves isolation and operation ownership.

The tests exercise real profile validation and cancellation-safe ownership;
there is no database, expiration process, or mock of internal state."""

import pytest

from src.memory.store import PlayerSession
from src.memory.models import PlayerProfile
from src.memory.store import (
    SessionBusy,
    SessionStore,
)


def test_profiles_are_isolated_and_busy_ownership_is_always_released() -> None:
    """An invalid edit or interrupted operation must not corrupt another session."""
    store: SessionStore = SessionStore()
    first: PlayerSession = store.create_session()
    second: PlayerSession = store.create_session()
    store.update_profile(first.id, {"name": "Jordan", "annual_budget": 25000})
    assert store.read_session(second.id).profile.name is None
    with pytest.raises(ValueError):
        store.update_profile(first.id, {"annual_budget": -1})
    assert store.read_session(first.id).profile.annual_budget == 25000
    with pytest.raises(RuntimeError, match="interrupted"):
        with store.own_operation(first.id):
            with pytest.raises(SessionBusy):
                with store.own_operation(first.id):
                    pass
            raise RuntimeError("interrupted")
    with store.own_operation(first.id):
        assert store.read_session(first.id).busy
    assert not store.read_session(first.id).busy


def test_unchanged_profile_edit_cannot_clear_an_outdated_assessment() -> None:
    """A second save must still offer reanalysis after an actual earlier change."""
    from src.memory.models import AssessmentSnapshot

    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    session.assessments.append(
        AssessmentSnapshot(
            profile=session.profile.model_copy(deep=True),
            answer="Earlier answer",
            program_ids=[],
            evidence=[],
        )
    )
    store.update_profile(session.id, {"annual_budget": 40000})
    assert session.analysis_stale
    store.update_profile(session.id, {"annual_budget": 40000})
    assert session.analysis_stale
    assert session.assessments[0].profile.annual_budget is None


@pytest.mark.parametrize("path", ["Freshman", "Transfer"])
def test_recruiting_path_accepts_only_freshman_or_transfer(path: str) -> None:
    """Save either supported route and reject the removed undecided choice."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    assert (
        store.update_profile(session.id, {"recruiting_path": path}).recruiting_path
        == path
    )
    with pytest.raises(ValueError):
        store.update_profile(session.id, {"recruiting_path": "undecided"})


def test_conversational_profile_values_keep_goals_and_degree_credential() -> None:
    """Accept natural casing while preserving the user's explicit academic route."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    profile: PlayerProfile = store.update_profile(
        session.id,
        {
            "recruiting_path": "freshman",
            "team": "men",
            "degree_level": "undergraduate",
            "credential": "Bachelor's degree",
            "singles_goal": "compete for a roster place",
            "doubles_goal": "undecided",
        },
    )
    assert profile.recruiting_path == "Freshman"
    assert profile.team == "Men"
    assert profile.degree_level == "Undergraduate"
    assert profile.credential == "Bachelor's degree"
    assert profile.singles_goal == "compete for a roster place"
    assert profile.doubles_goal == "undecided"
