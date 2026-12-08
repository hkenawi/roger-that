# Roger

Roger helps freshman and transfer college-tennis recruits explore programs,
compare their goals with a workbook test snapshot, keep a shortlist, and prepare
an editable coach introduction. Facts are historical, ratings may be generated,
and sessions disappear when the backend restarts. No live research or email sending.

## Tools

- `read_player_state`: read the confirmed profile, shortlist, and introduction.
- `update_player_profile`: validate and save explicit profile changes.
- `find_matching_programs`: apply hard requirements and return up to five programs.
- `read_program_evidence`: retrieve school, coach, roster, subject, and ranking records.
- `compare_recruit_with_program`: calculate fees, singles/doubles differences, and a 0–100 athletic opportunity score, including temporary what-ifs.
- `save_shortlist_entry`: save a selected program and player notes without duplicates.
- `remove_shortlist_entry`: remove a saved program.
- OpenAI Agents SDK + Gemini: run typed tools and generator–critic review (`src/agents/`).
- Pydantic + openpyxl: validate records and load the seven workbook sheets (`src/recruiting_data/`).
- FastAPI + HTML/CSS/JS: serve the chat and session profile (`src/api/`, `src/frontend/`, `src/memory/`).
- OpenTelemetry + Langfuse: instrument agent/model/tool work; hosted export needs optional credentials (`src/observability/`).
- pytest: run fixed-evidence workflow tests and explicit real-model evaluations (`test/`).

## Usage

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). From the repository root:

```sh
uv sync --frozen
cp .env.example .env
```

Set `GOOGLE_CLOUD_PROJECT` in `.env`. Authenticate locally with
`gcloud auth application-default login` using a project with Vertex AI access.
The default model is `vertex_ai/gemini-3.5-flash-lite` in `global`.
Langfuse keys are optional until its project is configured; keep credentials in
`.env`. Then start one worker:

```sh
uv run uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 1
```

Open [localhost:8000](http://localhost:8000). Chat or edit **Your profile**, save
programs, add notes, and click **Draft coach introduction**. If your profile is
empty, Roger prompts you to create it first for best results. Edit the draft and use
**Copy introduction**; nothing is sent. Expand **Tool call** rows inside the conversation for completed
tool inputs/results. The browser tab restores its session after refresh while
the backend retains it. Fees mean annual tuition and required fees for 2024–25;
food/housing is separate. Temporary comparisons do not update the saved profile.

Try these three queries in sequence:

1. “I'm Jordan, a freshman recruit for men's tennis in Fall 2027. My self-reported singles UTR is 11 and doubles UTR is 12; I have no match history to share. My singles goal is to compete for a roster place, and my doubles goal is undecided. I want a bachelor's in Computer Science, require Texas, am a Texas resident, and have a $60,000 annual tuition-and-required-fees ceiling. Recommend up to five programs.” Expect clarified or saved profile facts and bounded eligible options with snapshot limitations.
2. “What if my tuition-and-required-fees ceiling were $50,000 for Baylor? Keep this temporary and compare singles and doubles separately.” Expect the $58,100 snapshot fee to exceed that ceiling by $8,100, without changing the saved $60,000 budget or guaranteeing lineup positions.
3. “Save Baylor to my shortlist and prepare a short coach introduction from my saved facts. Omit anything I haven't provided.” Expect one saved program and a reviewed, editable introduction. Copy it, refresh, and confirm it remains in the same live session.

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
