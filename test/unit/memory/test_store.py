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


@pytest.mark.parametrize("rating_field", ["singles_rating", "doubles_rating"])
def test_player_ratings_accept_sixteen_and_reject_higher_values(
    rating_field: str,
) -> None:
    """Enforce the entered UTR ceiling without corrupting a saved valid rating."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(session.id, {rating_field: 16})
    assert getattr(session.profile, rating_field) == 16
    with pytest.raises(ValueError):
        store.update_profile(session.id, {rating_field: 16.01})
    assert getattr(session.profile, rating_field) == 16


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


def test_profiles_do_not_collect_or_require_recruiting_path() -> None:
    """A descriptive recruit label must not block program discovery."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    assert "recruiting_path" not in session.profile.model_dump()
    assert "recruiting_path" not in session.profile.list_missing_interview_fields()


def test_conversational_profile_values_keep_goals_and_degree_credential() -> None:
    """Accept natural casing while preserving the user's explicit academic route."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    profile: PlayerProfile = store.update_profile(
        session.id,
        {
            "team": "men",
            "degree_level": "undergraduate",
            "credential": "Bachelor's degree",
            "singles_goal": "compete for a roster place",
            "doubles_goal": "undecided",
        },
    )
    assert profile.team == "Men"
    assert profile.degree_level == "Undergraduate"
    assert profile.credential == "Bachelor's degree"
    assert profile.singles_goal == "compete for a roster place"
    assert profile.doubles_goal == "undecided"


@pytest.mark.parametrize("budget, states", [(60000, ["TX"]), (0, ["CA"]), (None, [])])
def test_budget_and_location_are_answered_by_their_values(
    budget: float | None,
    states: list[str],
) -> None:
    """Explicit values, including unrestricted blanks, need no confirmation flag."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(session.id, {"name": "Jordan"})
    assert not session.profile.budget_confirmed
    assert not session.profile.location_confirmed
    profile: PlayerProfile = store.update_profile(
        session.id,
        {
            "annual_budget": budget,
            "states": list(states),
        },
    )
    assert profile.budget_confirmed
    assert profile.location_confirmed
    assert profile.annual_budget == budget
    assert profile.states == states


def test_changing_degree_level_clears_a_hidden_incompatible_credential() -> None:
    """A removed form control must not leave an invisible bachelor's restriction."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(
        session.id,
        {
            "degree_level": "Undergraduate",
            "credential": "Bachelor's degree",
        },
    )
    store.update_profile(session.id, {"degree_level": "undergraduate"})
    assert session.profile.credential == "Bachelor's degree"
    store.update_profile(session.id, {"degree_level": "Graduate"})
    assert session.profile.credential is None
    store.update_profile(
        session.id,
        {
            "degree_level": "Graduate",
            "credential": "Master's degree",
        },
    )
    assert session.profile.credential == "Master's degree"


def test_initial_degree_capture_preserves_an_already_saved_credential() -> None:
    """Incremental conversation updates must not discard an explicit credential."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    store.update_profile(session.id, {"credential": "Bachelor's degree"})
    store.update_profile(session.id, {"degree_level": "Undergraduate"})
    assert session.profile.credential == "Bachelor's degree"


def test_new_profiles_default_to_undergraduate_without_interview_question() -> None:
    """Academic scope is an application default rather than a recruit question."""
    store: SessionStore = SessionStore()
    session: PlayerSession = store.create_session()
    assert session.profile.degree_level == "Undergraduate"
    assert "degree_level" not in session.profile.list_missing_interview_fields()
    store.update_profile(session.id, {"major": "Computer Science"})
    assert session.profile.degree_level == "Undergraduate"
