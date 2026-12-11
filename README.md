# Roger

Roger helps college-tennis recruits explore programs,
compare schools and athletic opportunity using available program data, and
maintain a shortlist. Facts are historical, ratings may be generated,
and sessions disappear when the backend restarts. No live research or email sending.

## Tools

- `read_player_state`: read the confirmed profile and shortlist.
- `update_player_profile`: validate and save explicit profile changes.
- `find_matching_programs`: apply hard requirements and return up to five programs ranked by a configurable blend of overall academics, tennis strength, and athletic fit.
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

The app opens directly to the recruiting chat. Use Set profile in the header to enter or edit your preferences. Your profile balances academics against tennis strength and controls how much athletic fit contributes to recommendations. Both sliders default to 50%. The recruiting room pairs an animated Roger bobblehead with chat, shows five compact school results, and saves all eligible matching schools after approved recommendations. Open the shortlist for details, notes, and Assess fit. Your profile remains editable from the header. Reduced-motion preferences disable continuous animation.

Try these three queries in sequence:

1. “I'm Jordan, recruiting for men's tennis in Fall 2027. My self-reported singles UTR is 11 and doubles UTR is 12; Rank singles and doubles equally; neither is a must-play requirement. I want a bachelor's in Computer Science, require Texas, am a Texas resident, and have a $60,000 annual tuition-and-required-fees ceiling. Recommend up to five programs.” Expect clarified or saved profile facts and bounded eligible options with snapshot limitations.
2. “What if my tuition-and-required-fees ceiling were $50,000 for Baylor? Keep this temporary and compare singles and doubles separately.” Expect the $58,100 snapshot fee to exceed that ceiling by $8,100, without changing the saved $60,000 budget or guaranteeing lineup positions.
3. “Save Baylor to my shortlist with the note 'Ask about Computer Science'.” Refresh and confirm the program, note, profile, and previous comparison remain. Then ask: “Change my confirmed budget to $45,000. Just save it for now.” Expect the new budget to be saved and Roger to offer updated analysis without running it automatically.
