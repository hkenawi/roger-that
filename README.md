# Roger

Roger helps college-tennis recruits explore programs,
compare schools and athletic opportunity using available program data, and
maintain a shortlist. Facts are historical, ratings may be generated,
and sessions disappear when the backend restarts. No live research or email sending.

## Tools

- `read_player_state`: read the confirmed profile and shortlist.
- `update_player_profile`: validate and save explicit profile changes.
- `find_matching_programs`: apply hard requirements and return up to five programs ranked by a configurable balance of athletic fit and team strength.
- `read_program_evidence`: retrieve school, coach, roster, subject, and ranking records.
- `compare_recruit_with_program`: calculate fees, singles/doubles differences, and a 0–100 athletic opportunity score, including temporary what-ifs.
- `save_shortlist_entry`: save a selected program and player notes without duplicates.
- `remove_shortlist_entry`: remove a saved program.
- Structured output (Tools and Harnesses): validate generator answers and critic verdicts (`src/agents/models.py`).
- RunContext / State (Tools and Harnesses): give tools trusted session context and retain player preferences (`src/agents/generator/tools.py`, `src/memory/store.py`).
- Generator/Critic (Multi-Agent): use Gemini through the OpenAI Agents SDK with bounded review (`src/agents/runner.py`).
- Pydantic + openpyxl: validate records and load the seven program-data collections (`src/recruiting_data/`).
- FastAPI + HTML/CSS/JS: serve the chat and session profile (`src/api/`, `src/frontend/`, `src/memory/`).
- OpenTelemetry + OpenInference: print focused request, agent/model/tool, critic, and profile/shortlist mutation traces to stdout (`src/observability/`).
- pytest model checks: run fixed program-data scenarios with deterministic checks and explicit real-model cases (`test/integration/test_agent_evaluations.py`, `test/integration/test_recruiting_workflow.py`).

## Usage

Use Python 3.12 or later and [uv](https://docs.astral.sh/uv/). From the repository root:

```sh
uv sync --frozen
cp .env.example .env
```

Set `GOOGLE_CLOUD_PROJECT` in `.env`. Authenticate locally with
`gcloud auth application-default login` using a project with Vertex AI access.
The default model is `vertex_ai/gemini-3.5-flash-lite` in `global`.
Traces print to stdout by default, including tool arguments and critic feedback.
Set
`ROGER_TRACING_ENABLED=false` to disable them. Then start one worker:

```sh
uv run uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 1
```

Open [localhost:8000](http://localhost:8000). Use **Edit profile** in the left
panel, ask questions in chat, and save schools. Open **Shortlist** in the header
to review saved schools, coaches, team UTR averages, seniors, and your playing
score, or edit notes. Scores follow your singles/doubles priority. Required play
is checked independently; only an explicit sophomore/junior start allows a
0.5 UTR shortfall with the improvement needed explained. Approved recommendations
are added automatically. The bottom cards show up to
three shortlist schools. Use × to hide a card and show the next school without
removing it from the shortlist; **Show hidden schools** restores them. Expand
**Tool call** rows beneath answers for completed
tool inputs/results. The browser tab restores its session after refresh while
the backend retains it. Fees mean annual tuition and required fees for 2024–25;
food/housing is separate. Saving a blank budget means no ceiling; blank states
mean any location. Entered values apply without confirmation checkboxes.
Temporary comparisons do not update the saved profile. **Ranking balance** in
Edit profile defaults to 50% athletic fit / 50% team strength; adjust it and save
to change that balance. Must-play requirements remain separate filters.

Try these three queries in sequence:

1. “I'm Jordan, recruiting for men's tennis in Fall 2027. My self-reported singles UTR is 11 and doubles UTR is 12; Rank singles and doubles equally; neither is a must-play requirement. I want a bachelor's in Computer Science, require Texas, am a Texas resident, and have a $60,000 annual tuition-and-required-fees ceiling. Recommend up to five programs.” Expect clarified or saved profile facts and bounded eligible options with snapshot limitations.
2. “What if my tuition-and-required-fees ceiling were $50,000 for Baylor? Keep this temporary and compare singles and doubles separately.” Expect the $58,100 snapshot fee to exceed that ceiling by $8,100, without changing the saved $60,000 budget or guaranteeing lineup positions.
3. “Save Baylor to my shortlist with the note 'Ask about Computer Science'.” Refresh and confirm the program, note, profile, and previous comparison remain. Then ask: “Change my confirmed budget to $45,000. Just save it for now.” Expect the new budget to be saved and Roger to offer updated analysis without running it automatically.

Run the fast suite without model credentials:

```sh
uv run pytest
uv run pyright
uv run ruff check src test --select F,E9
```

Run the genuine model evaluations or the complete browser journey explicitly:

```sh
uv run pytest -m model_eval --tb=short
uv run playwright install chromium
uv run pytest test/e2e -m browser
```

Cloud deployment and Git push are owner-managed. After deployment, replace the
copied Bibs URL in `submission.json` with Roger's actual URL. Complete your own
`DESIGN.md`; it has intentionally been left untouched.
