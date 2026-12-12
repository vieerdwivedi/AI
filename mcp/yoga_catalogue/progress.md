# Yoga Catalogue MCP server: progress

Local, offline server for a yoga pose and sequence catalogue. Port **8090** (`YOGA_MCP_HOST` / `YOGA_MCP_PORT`). Server name `yoga-catalogue`.
Sibling servers use ports 8000-8080; 8090 was free when this was written.

## Where I am
- **Built and tested (2026-12-12).** 48 poses, 8 sequences, 8 tools, 4 resources, 1 prompt.
- `test/test_yoga.py`: 15 tests pass (data integrity, engine, real FastMCP object in-process).
- `test/try_client.py`: all calls pass over a real MCP client, stdio and streamable-http, including the three error cases.
- Not connected to the orchestrator; no agent plug-in exists for it.

## Design decisions
- Flat modules (`yoga_data`, `yoga_engine`, `yoga_server`) and `main.py`, like the other servers; run as a script, never `python -m`, no `__init__.py` in `mcp/`.
- All logic lives in `yoga_engine.py` with no MCP import, so it is testable on its own. `CatalogueError` subclasses `ValueError`, so FastMCP returns it as a clean tool error.
- `build_practice` is deterministic and rule-based (see Readme). A first version drew only goal-matched poses and underfilled long practices; it also put Plank and Chair into a
  sleep practice and never selected restorative poses (they were mapped to a phase that was skipped). Fixed by: top-up from other eligible poses, calming goals restricted to calming
  categories, restorative poses placed in the cool-down, explicit flow order per phase, longer hold cap for calming goals.

## Known gaps
- Pose content is general knowledge, not reviewed by a yoga teacher or clinician. Cautions are general; this is not medical advice.
- Beginner practices of about 60+ minutes run short (the catalogue has 48 poses); the result says so in a `note`.
- No images or pose diagrams. No Sanskrit transliteration beyond the plain names (no diacritics).
- Search is keyword-based (no stemming or synonyms beyond the aliases in the data).

## Session log
- 2026-12-12: created the server, data (48 poses, 8 sequences), engine, tests; added to root `Readme.md` (tree entry and section).
