"""Verify the entire application through real browser controls and HTTP routes.

Only the external model is scripted. Chromium drives the real SDK tools, data,
review workflow, Uvicorn server, frontend state, and refresh restore."""

import json
import time
import pytest
import socket
import uvicorn
import threading

from collections.abc import Iterator
from playwright.sync_api import Page
from playwright.sync_api import Route
from playwright.sync_api import Locator
from playwright.sync_api import APIResponse
from openai.types.responses import ResponseFunctionToolCall

from src.config import load_settings
from test.model_stub import ScriptedModel
from src.api.app import create_application
from src.config import ApplicationSettings
from src.agents.runner import RecruitingTurnRunner
from src.recruiting_data.models import ProgramRecord
from src.agents.critic.agent import create_critic_agent
from src.recruiting_data.models import RecruitingDataset
from src.agents.models import (
    CriticVerdict,
    AgentCandidate,
)
from src.agents.generator.agent import create_generator_agent


@pytest.fixture
def journey_url(
    dataset: RecruitingDataset, request: pytest.FixtureRequest
) -> Iterator[str]:
    """Serve the real application with a finite external-provider script."""
    settings: ApplicationSettings = load_settings()
    program: ProgramRecord = next(
        p
        for p in dataset.programs.values()
        if p.college == "Baylor University" and p.team == "Men"
    )

    def create_call(
        name: str, arguments: dict[str, object], identifier: str
    ) -> ResponseFunctionToolCall:
        """Create a provider tool call with a unique invocation ID."""
        return ResponseFunctionToolCall(
            type="function_call",
            name=name,
            arguments=json.dumps(arguments),
            call_id=identifier,
        )

    model: ScriptedModel = ScriptedModel(
        [
            AgentCandidate(
                kind="interview", message="What are your singles and doubles goals?"
            ).model_dump_json(),
            create_call(
                "update_player_profile",
                {
                    "changes": [
                        {"field": "singles_goal", "value": "compete"},
                        {"field": "athletic_priority", "value": "both"},
                        {"field": "doubles_goal", "value": "undecided"},
                    ]
                },
                "goals-1",
            ),
            create_call(
                "find_matching_programs",
                {"school_query": "Baylor", "offset": 0},
                "find-1",
            ),
            create_call(
                "compare_recruit_with_program",
                {"program_id": program.id, "temporary_changes": []},
                "compare-1",
            ),
            AgentCandidate(
                kind="recommendation",
                message="Baylor fits this snapshot budget.",
                program_ids=[program.id],
            ).model_dump_json(),
            create_call(
                "compare_recruit_with_program",
                {
                    "program_id": program.id,
                    "temporary_changes": [{"field": "annual_budget", "value": 50000}],
                },
                "compare-2",
            ),
            AgentCandidate(
                kind="comparison",
                message="At $50,000, Baylor is excluded. This is temporary.",
                program_ids=[program.id],
            ).model_dump_json(),
        ]
    )
    if getattr(request, "param", None) == "profile_update":
        acknowledgment: str = AgentCandidate(
            kind="interview",
            message="I have updated your singles UTR to 11.2.",
        ).model_dump_json()
        model = ScriptedModel(
            [
                acknowledgment,
                create_call(
                    "update_player_profile",
                    {"changes": [{"field": "singles_rating", "value": 11.2}]},
                    "update-utr",
                ),
                acknowledgment,
            ]
        )
    runner: RecruitingTurnRunner = RecruitingTurnRunner(
        create_generator_agent(settings, model),
        create_critic_agent(
            settings,
            ScriptedModel(
                [
                    CriticVerdict(
                        sufficient=True, feedback="Sufficient"
                    ).model_dump_json(),
                ]
                * 2
            ),
        ),
    )
    listener: socket.socket = socket.socket()
    listener.bind(("127.0.0.1", 0))
    port: int = listener.getsockname()[1]
    server: uvicorn.Server = uvicorn.Server(
        uvicorn.Config(create_application(settings, dataset, runner), log_level="error")
    )
    thread: threading.Thread = threading.Thread(
        target=server.run, kwargs={"sockets": [listener]}, daemon=True
    )
    thread.start()
    deadline: float = time.monotonic() + 10
    while not server.started and thread.is_alive() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert server.started
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join(timeout=5)
    listener.close()


@pytest.mark.browser
def test_player_journey(page: Page, journey_url: str) -> None:
    """Discover, compare, shortlist, save notes, and restore on refresh."""
    page.set_viewport_size({"width": 1440, "height": 1100})
    page.goto(journey_url)
    page.wait_for_function("!document.querySelector('#send').disabled")
    page.locator("#messages").get_by_text("set your profile", exact=False).wait_for()
    assert "workbook" not in page.locator("body").inner_text().lower()
    assert page.locator("#draft-introduction, #draft-form").count() == 0
    assert (
        page.get_by_role("button", name="Draft coach introduction", exact=True).count()
        == 0
    )
    page.get_by_role("button", name="Explore a school", exact=True).click()
    assert page.locator("#query").input_value() == "Tell me about "
    page.get_by_role("button", name="Assess my fit", exact=True).click()
    assert page.locator("#query").input_value() == "Assess my athletic fit at "
    page.locator("#query").fill("Help me find schools")
    pending: list[Route] = []
    page.route("**/chat", lambda route: pending.append(route))
    page.locator("#query").press("Enter")
    page.locator("#messages .user").get_by_text(
        "Help me find schools", exact=False
    ).wait_for(timeout=1500)
    page.locator("#messages .assistant").filter(has_text="Roger is working…").wait_for(
        timeout=1500
    )
    assert page.locator("#query").input_value() == ""
    pending[0].continue_()
    page.unroute("**/chat")
    page.get_by_text("What are your singles and doubles goals?", exact=False).wait_for()
    page.screenshot(path="/private/tmp/roger-desktop.png")
    assert page.get_by_role("heading", name="Recruiting", exact=True).is_visible()
    assert "YOUR NEXT COURT STARTS HERE" not in page.locator("body").inner_text()
    page.get_by_role("button", name="Edit profile", exact=True).click()
    form: Locator = page.locator("#profile-form")
    assert page.locator("#profile-summary").is_hidden()
    assert page.locator("#profile-prompt").is_hidden()
    assert page.locator(".profile-panel").evaluate("node => node.scrollTop") == 0
    form.locator('[name="name"]').fill("Unsaved edit")
    page.get_by_role("button", name="Cancel", exact=True).click()
    assert form.is_hidden()
    assert page.locator("#profile-summary").is_visible()
    page.get_by_role("button", name="Edit profile", exact=True).click()
    assert form.locator('[name="name"]').input_value() == ""
    for field in (
        "singles_goal",
        "doubles_goal",
        "tennis_background",
        "additional_notes",
        "credential",
        "degree_level",
        "major_strength",
        "budget_confirmed",
        "location_confirmed",
    ):
        assert form.locator(f'[name="{field}"]').count() == 0
    assert form.locator('[name="recruiting_path"]').count() == 0
    assert form.evaluate("""node => {
        const residency = node.elements.namedItem('residency_state');
        const states = node.elements.namedItem('states');
        return residency.getBoundingClientRect().top === states.getBoundingClientRect().top;
    }""")
    for key, value in {
        "name": "Jordan",
        "singles_rating": "11",
        "doubles_rating": "12",
        "arrival_season": "2027",
        "major": "Computer Science",
        "annual_budget": "60000",
        "residency_state": "TX",
        "states": "TX",
    }.items():
        form.locator(f'[name="{key}"]').fill(value)
    for key, value in {
        "team": "Men",
    }.items():
        form.locator(f'[name="{key}"]').select_option(value)
    page.get_by_role("button", name="Save profile", exact=True).click()
    page.get_by_text("Profile saved.", exact=True).wait_for()
    assert form.is_hidden()
    assert page.locator("#profile-summary").is_visible()
    assert "Jordan" in page.locator("#profile-summary").inner_text()
    page.locator("#messages").get_by_text(
        "now I know your preferences", exact=False
    ).wait_for()
    page.locator("#query").fill(
        "Find programs in Texas. My singles goal is to compete; my doubles goal is undecided."
    )
    page.locator("#send").click()
    page.get_by_role("heading", name="Baylor University", exact=True).wait_for()
    page.get_by_role("link", name="View schools (1)", exact=True).click()
    assert "Recruiting opportunity score" not in page.locator("#programs").inner_text()
    page.locator("#programs").get_by_role(
        "button", name="Assess fit", exact=True
    ).click()
    assessment: Locator = page.locator("#fit-assessment")
    assert assessment.is_visible()
    page.screenshot(path="/private/tmp/roger-fit-assessment.png")
    assert "Singles fit" in assessment.inner_text()
    assert "Doubles fit" in assessment.inner_text()
    assert "29.3 / 100" in assessment.inner_text()
    assert "All listed seniors are assumed to leave" in assessment.inner_text()
    page.get_by_role("button", name="Close assessment", exact=True).click()
    assert "workbook" not in page.locator("body").inner_text().lower()
    assert page.get_by_role(
        "button", name="Saved to shortlist ✓", exact=True
    ).is_visible()
    page.get_by_role("button", name="Shortlist (1)", exact=True).click()
    page.get_by_text("1 SAVED", exact=True).wait_for()
    page.locator("#shortlist").get_by_text("Michael Woodson", exact=True).wait_for()
    assert "Average singles UTR" in page.locator("#shortlist").inner_text()
    assert "Average doubles UTR" in page.locator("#shortlist").inner_text()
    assert "Seniors graduating (assumed)" in page.locator("#shortlist").inner_text()
    assert "Your playing score" not in page.locator("#shortlist").inner_text()
    assert "Recommendation score" in page.locator("#shortlist").inner_text()
    page.locator("#shortlist textarea").fill("Ask about Computer Science")
    page.get_by_role("button", name="Save notes", exact=True).click()
    page.wait_for_function("!document.querySelector('#send').disabled")
    page.get_by_role("button", name="Close shortlist", exact=True).click()
    page.get_by_role("button", name="Saved to shortlist ✓", exact=True).click()
    page.wait_for_function("!document.querySelector('#send').disabled")
    assert (
        page.locator("#shortlist textarea").input_value()
        == "Ask about Computer Science"
    )
    page.locator("#query").fill(
        "What if my budget were $50,000 for Baylor? Do not change my profile."
    )
    page.locator("#send").click()
    page.get_by_text("At $50,000, Baylor is excluded", exact=False).wait_for()
    assert form.locator('[name="annual_budget"]').input_value() == "60000"
    page.locator("#programs").get_by_text(
        "Budget check: excluded", exact=False
    ).wait_for()
    page.reload()
    page.wait_for_function("!document.querySelector('#send').disabled")
    assert (
        page.locator("#shortlist textarea").input_value()
        == "Ask about Computer Science"
    )
    assert form.locator('[name="name"]').input_value() == "Jordan"
    page.get_by_role("button", name="Shortlist (1)", exact=True).click()
    assert page.locator("#shortlist textarea").is_visible()
    page.get_by_role("button", name="Close shortlist", exact=True).click()
    assert "Undergraduate" not in page.locator("#profile-summary").inner_text()
    assert page.locator("#messages .tool-call").count() == 4
    page.locator("#messages .tool-call summary").first.click()
    page.locator("#messages .tool-call pre").first.wait_for()
    page.get_by_role("button", name="Edit profile", exact=True).click()
    balance: Locator = page.locator("#ranking-balance")
    balance.focus()
    balance.press("Home")
    balance.press("ArrowRight", no_wait_after=True)
    assert (
        page.locator("#ranking-balance-value").inner_text()
        == "10% academics / 90% tennis strength"
    )
    fit_weight: Locator = page.locator("#fit-weight")
    assert fit_weight.input_value() == "0.5"
    fit_weight.fill("0.7")
    fit_weight.dispatch_event("input")
    assert "70% athletic fit" in page.locator("#fit-weight-value").inner_text()
    page.get_by_role("button", name="Save profile", exact=True).click()
    page.wait_for_function("!document.querySelector('#send').disabled")
    assert (
        "10% academics / 90% tennis strength"
        in page.locator("#profile-summary").inner_text()
    )
    page.reload()
    page.wait_for_function("!document.querySelector('#send').disabled")
    assert balance.input_value() == "0.1"
    assert fit_weight.input_value() == "0.7"
    assert (
        "10% academics / 90% tennis strength"
        in page.locator("#profile-summary").inner_text()
    )
    page.get_by_role("button", name="Edit profile", exact=True).click()
    divisions: Locator = form.get_by_role(
        "group", name="Required divisions", exact=True
    )
    assert divisions.locator("label").all_text_contents() == [
        "D1",
        "D2",
        "D3",
        "NAIA",
        "NJCAA",
    ]
    assert divisions.get_by_role("checkbox", checked=True).count() == 0
    divisions.get_by_role("checkbox", name="D1", exact=True).check()
    divisions.get_by_role("checkbox", name="D2", exact=True).check()
    page.get_by_role("button", name="Save profile", exact=True).click()
    page.wait_for_function("!document.querySelector('#send').disabled")
    assert "D1, D2" in page.locator("#profile-summary").inner_text()
    page.reload()
    page.wait_for_function("!document.querySelector('#send').disabled")
    page.get_by_role("button", name="Edit profile", exact=True).click()
    assert divisions.get_by_role("checkbox", name="D1", exact=True).is_checked()
    assert divisions.get_by_role("checkbox", name="D2", exact=True).is_checked()
    divisions.get_by_role("checkbox", name="D1", exact=True).uncheck()
    divisions.get_by_role("checkbox", name="D2", exact=True).uncheck()
    page.get_by_role("button", name="Save profile", exact=True).click()
    page.wait_for_function("!document.querySelector('#send').disabled")
    page.reload()
    page.wait_for_function("!document.querySelector('#send').disabled")
    assert divisions.get_by_role("checkbox", checked=True).count() == 0
    assert "Any division" in page.locator("#profile-summary").inner_text()
    page.evaluate("window.scrollTo(0, 0)")
    page.screenshot(path="/private/tmp/roger-updated-desktop.png", full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.screenshot(path="/private/tmp/roger-mobile.png")


@pytest.mark.browser
def test_failed_send_preserves_input_and_retry_does_not_duplicate_message(
    page: Page,
    journey_url: str,
) -> None:
    """Keep an unsuccessful message recoverable and replace it after a retry."""
    page.goto(journey_url)
    page.wait_for_function("!document.querySelector('#send').disabled")
    page.route(
        "**/chat",
        lambda route: route.fulfill(
            status=503,
            content_type="application/json",
            body='{"detail":"Connection unavailable. Please retry."}',
        ),
    )
    page.locator("#query").fill("Help me find schools")
    page.locator("#send").click()
    page.get_by_text("Connection unavailable. Please retry.", exact=True).wait_for()
    assert page.locator("#query").input_value() == "Help me find schools"
    assert page.locator("#messages .user").count() == 1
    assert "Roger is working…" not in page.locator("#messages").inner_text()
    page.unroute("**/chat")
    page.locator("#query").press("Enter")
    page.get_by_text("What are your singles and doubles goals?", exact=False).wait_for()
    assert page.locator("#messages .user").count() == 1


@pytest.mark.browser
def test_front_page_shows_three_shortlist_schools_and_hides_without_removing(
    page: Page,
    journey_url: str,
    dataset: RecruitingDataset,
) -> None:
    """Advance to the next saved school and retain dismissals through refresh."""
    schools: list[ProgramRecord] = sorted(
        [program for program in dataset.programs.values() if program.team == "Men"],
        key=lambda program: program.college,
    )[:4]
    page.goto(journey_url)
    page.wait_for_function("!document.querySelector('#send').disabled")
    session_id: str = page.evaluate("sessionStorage.getItem('roger.session')")
    for school in schools:
        response: APIResponse = page.request.put(
            f"{journey_url}/api/sessions/{session_id}/shortlist/{school.id}",
            data={"notes": "Keep this school"},
        )
        assert response.ok
    page.reload()
    page.wait_for_function("!document.querySelector('#send').disabled")
    cards: Locator = page.locator("#programs .program-card h3")
    assert cards.all_text_contents() == [school.college for school in schools[:3]]
    page.get_by_role(
        "button", name=f"Hide {schools[0].college} (Men) from front page", exact=True
    ).click()
    assert cards.all_text_contents() == [school.college for school in schools[1:]]
    page.get_by_role("button", name="Shortlist (4)", exact=True).click()
    assert page.locator("#shortlist .shortlist-item").count() == 4
    page.locator("#shortlist").get_by_role(
        "heading", name=schools[0].college, exact=True
    ).wait_for()
    page.get_by_role("button", name="Close shortlist", exact=True).click()
    page.reload()
    page.wait_for_function("!document.querySelector('#send').disabled")
    assert cards.all_text_contents() == [school.college for school in schools[1:]]
    page.get_by_role("button", name="Show hidden schools", exact=True).click()
    assert cards.all_text_contents() == [school.college for school in schools[:3]]
    for school in schools:
        page.get_by_role(
            "button", name=f"Hide {school.college} (Men) from front page", exact=True
        ).click()
    assert cards.count() == 0
    assert page.get_by_role("button", name="Shortlist (4)", exact=True).is_visible()
    page.get_by_role("button", name="Show hidden schools", exact=True).click()
    assert cards.count() == 3


@pytest.mark.browser
@pytest.mark.parametrize("journey_url", ["profile_update"], indirect=True)
def test_chat_profile_update_refreshes_sidebar_and_uses_square_controls(
    page: Page,
    journey_url: str,
) -> None:
    """Repair an unsaved model acknowledgment and display the confirmed UTR."""
    page.goto(journey_url)
    page.wait_for_function("!document.querySelector('#send').disabled")
    assert "Up to 120 seconds per analysis" not in page.locator("body").inner_text()
    assert page.locator(".panel, button, textarea, input, select").evaluate_all(
        "nodes => nodes.every(node => getComputedStyle(node).borderTopLeftRadius === '0px')"
    )
    page.locator("#query").fill("Update my singles UTR to 11.2")
    page.locator("#send").click()
    page.locator("#messages .assistant").get_by_text(
        "I have updated your singles UTR to 11.2.", exact=False
    ).wait_for()
    assert "Singles 11.2" in page.locator("#profile-summary").inner_text()
    assert page.locator('#profile-form [name="singles_rating"]').input_value() == "11.2"
    assert page.locator("#messages .tool-call").count() == 1
    page.reload()
    page.wait_for_function("!document.querySelector('#send').disabled")
    assert "Singles 11.2" in page.locator("#profile-summary").inner_text()
