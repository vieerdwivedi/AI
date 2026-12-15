# Mundane Astrology MCP

Western and Vedic **mundane astrology** (astrology of nations, world events, seasons and cycles) as an MCP server:
exact astronomy from the Swiss Ephemeris plus a sourced knowledge base. 33 tools, no web access, no API keys.

```
python mcp/mundane/main.py --http          # http://127.0.0.1:8120/mcp   (agents connect here)
python mcp/mundane/main.py --http --port 9000 --host 0.0.0.0
python mcp/mundane/main.py                 # stdio
```
Env: `MUNDANE_MCP_HOST`, `MUNDANE_MCP_PORT` (default 8120). Run as a script, **not** `python -m` (the folder name `mcp` would shadow the SDK; do not add `__init__.py`).
Tests: `cd mcp/mundane && ../../.venv/bin/python -m pytest test -q` (34 tests).

## Principle: astronomy is exact, interpretation is tradition
Calculation tools return facts (ingress, eclipse, conjunction, station times; positions). Knowledge tools return what a tradition says, with its source.
`get_evidence_and_limits` states that mundane astrology has **no demonstrated predictive validity**; the server instructions tell the client not to present forecasts as facts.

## Tools
| Group | Tools |
|---|---|
| Knowledge | `mundane_overview`, `list_topics`, `get_topic`, `get_mundane_houses`, `get_mundane_planets`, `get_glossary`, `get_sources`, `get_evidence_and_limits`, `search_knowledge` |
| Positions and charts | `get_planet_positions`, `cast_chart`, `list_solar_ingresses`, `get_ingress_chart`, `find_lunations`, `list_eclipses`, `get_eclipse_chart` |
| Cycles | `find_planet_aspects`, `get_planet_ingresses`, `get_planet_stations`, `get_great_conjunctions`, `get_cycle_state`, `get_barbault_index`, `get_mundane_snapshot` |
| Nation and event charts | `list_world_charts`, `get_world_chart`, `transits_to_chart`, `get_planetary_returns` |
| Vedic (Jyotisha Samhita) | `get_samvatsara`, `get_ugadi`, `get_nava_nayaka`, `get_sun_nakshatra_entry`, `get_kurma_chakra`, `get_graha_yuddha` |

All calculation tools accept `zodiac` (`tropical` / `sidereal`) and `ayanamsa` (LAHIRI default, RAMAN, KP, FAGAN_BRADLEY, YUKTESHWAR, TRUE_CITRA), and `tz` (IANA name or UTC offset in hours; use an LMT offset such as `-5.011` for old dates).

## Files
| File | Role |
|---|---|
| `main.py` | Entry point (`--http` / stdio) |
| `mundane_server.py` | FastMCP tool definitions |
| `md_astro.py` | Swiss Ephemeris core: time, positions, houses, root finding, aspects |
| `md_events.py` | Charts, ingresses, lunations, eclipses (+ Saros neighbours, local circumstances), aspects, stations, great conjunctions, cycle state, Barbault index |
| `md_vedic.py` | Samvatsara, Ugadi (kshaya tithi aware), Nava Nayaka, Sun-nakshatra entries, Kurma Chakra, Graha Yuddha |
| `md_charts.py` | Curated founding charts with reliability notes; transits and returns |
| `md_knowledge.py` | Topics, houses, planets, glossary, sources, evidence |
| `test/` | pytest suite checked against published values |
| `progress.md` | Design, research notes, verification results, known gaps |

## Honest limits
- Ephemeris: Swiss Ephemeris data files are not installed, so the built-in Moshier ephemeris is used (arc-second level for the Sun/planets; ample for this purpose). `ephemeris` in results says which one ran.
- Founding charts are conventions; only seven are included, each with a reliability note.
- Nava Nayaka weekday conventions and almanacs differ; the tool shows both civil-weekday and sunrise-weekday lords and flags disagreements.
- Kurma Chakra region lists contain only what could be confirmed; see `progress.md`.
