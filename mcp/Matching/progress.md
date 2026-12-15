# Matching MCP: progress log

## Status: complete (v1)
13 tools, 78 pytest checks (table integrity, a published worked example, ephemeris identities, hand-checkable manual charts, exhaustive pair bounds, a real MCP stdio run
over every tool plus 8 rejected-input cases). HTTP mode checked (port 8080).

## Built
- `mt_data.py` tables; `mt_core.py` eight kootas + dosha cancellations; `mt_south.py` ten poruthams; `mt_astro.py` input model + Swiss Ephemeris;
  `mt_dosha.py` Mangal dosha, 7th house, navamsa; `mt_engine.py` orchestration, Vimshottari, partner search, variants; `mt_knowledge.py` rule text and sources;
  `mt_server.py` FastMCP tools; `main.py` entry point.
- Research: `RESEARCH.md` (sources, disagreements, PyJHora defects found: Tara inverted, Varna indexed with the wrong list, Vedha by sums).

## Decisions
- Rules are reported, never turned into a verdict. Cancellation rules are listed with a source tier and not applied silently; the total is shown both ways.
- Table disagreements are options, defaults chosen to reproduce the published worked example (17.5/36).
- Not built (sources conflict or out of scope): Papasamya weights, Navamsa matching score, Abhijit nakshatra.

## Known limits
- Vashya for Sagittarius/Capricorn needs the Moon's longitude; star-only input flags the straddling pada and returns both scores.
- Vimshottari uses a 365.25-day year; other software may differ by days.
- Moshier fallback ephemeris is used when Swiss Ephemeris files are absent (arc-second level accuracy for the Moon).
