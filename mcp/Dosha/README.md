# Dosha MCP

Natal-chart **doshas** in Vedic astrology (Jyotish), computed from birth data or a manual chart with the Swiss Ephemeris, with an **evidence tier on every rule** and every cancellation condition evaluated separately. It reports placements and sourced rules; it does not give predictions, severity percentages, or decisions about marriage, health or money.

> "Dosha" here means the Jyotish term. The Ayurvedic doshas (vata/pitta/kapha) are a different system and are not covered.

## Run

```bash
/workspaces/AI/.venv/bin/python mcp/Dosha/main.py            # stdio
/workspaces/AI/.venv/bin/python mcp/Dosha/main.py --http     # http://127.0.0.1:8100/mcp
```

Env: `DOSHA_MCP_HOST`, `DOSHA_MCP_PORT` (default 8100). Run as a script, not `python -m`, so the folder name `mcp` does not shadow the MCP SDK. `--host 0.0.0.0` has no authentication.

Client config (stdio):

```json
{"mcpServers": {"dosha": {"command": "/workspaces/AI/.venv/bin/python", "args": ["/workspaces/AI/mcp/Dosha/main.py"]}}}
```

Dependencies: `pip install -r mcp/Dosha/requirements.txt` (mcp, pyswisseph, pydantic).

## Input: `state`

Every chart tool takes a `state` (the server is stateless). Give **either**:

* birth data: `date_of_birth`, `time_of_birth`, `latitude`, `longitude`, and `timezone` (IANA) or `timezone_offset_hours`; optional `ayanamsa` (LAHIRI default) and `node` (`mean`/`true`); or
* a manual chart: `manual_lagna` and `manual_planets` (Sun..Saturn + Rahu; Ketu derived), each a sign or `{sign, degree, retrograde}`. Without degrees, 15° is assumed and nakshatra/Gandmool/Gandanta/navamsa/orb results are flagged unreliable.

Supported birth years 1000–2999. Polar latitudes work (Porphyry for the ascendant) but carry a warning.

## Tools

| Group | Tool | What it does |
|---|---|---|
| Chart | `get_chart` | Sidereal rasi chart, navamsa, nakshatra |
| | `scan_doshas` | Everything below in one call, one tiered line per dosha |
| Natal doshas | `mangal_dosha` | Mars in 5 or 6 houses from lagna/Moon/Venus; 10 cancellation rows |
| | `compare_mangal` | Two charts side by side (dosha-samya) |
| | `kala_sarpa` | Complete/partial, type by Rahu house; `degree` or `sign` method |
| | `conjunction_doshas` | Guru Chandal, Shrapit, Angarak, Surya/Chandra Grahan, Vish; `sign` or `orb` |
| | `pitra_dosha` | Counted indicators (no single classical definition) |
| | `kemadruma` | BPHS definition (Sun and nodes excluded) + cancellations |
| | `gandmool` | Moon in the six junction nakshatras, per-pada text (two variants) |
| | `gandanta_scan` | Lagna and 9 grahas at wide / narrow / nakshatra width |
| Timing | `sade_sati_status` | Phase on a date + next change; give `state` or just `moon_sign` |
| | `sade_sati_timeline` | Cycles with rising/peak/setting and Dhaiya/Ashtama periods (≤100 years) |
| Reliability | `birth_time_sensitivity` | Which doshas flip within ± N minutes of birth time |
| Utilities | `nakshatra_of_longitude`, `gandanta_of_longitude` | Chart-free |
| Knowledge | `list_topics`, `get_topic`, `explain_dosha`, `search_knowledge`, `glossary`, `list_sources`, `list_conventions` | Sourced explanations |

## Evidence tiers

| Tier | Meaning |
|---|---|
| `classical` | Rule in a named primary text the authors could trace (e.g. Kemadruma in BPHS) |
| `tradition` | Widely cited and attributed to classical authority, but reached only through secondary sources; attribution unverified |
| `popular` | Modern/regional practice with no known primary-text support (e.g. **Kala Sarpa is not in the classics**) |
| `computational` | Derived arithmetic |

All sources in this build are secondary pages and one translation read through search snippets; **verse attributions and numbers were not checked against primary texts**. The tiers say exactly that.

## Where schools disagree (options, not hidden choices)

Mangal: 5 vs 6 houses, Moon/Venus as references. Kala Sarpa: exact-degree vs whole-sign hemming. Conjunction doshas: same sign vs orb, Ketu with Jupiter or not. Kemadruma: whether nodes/Sun count. Gandanta: three published widths. Ayanamsa and node type. Every result states the option used.

## Out of scope (see the neighbouring MCPs)

Ashtakoota including Nadi, Bhakoot, Gana doshas → **Matching**. Remedies → **remedies**. Dasha timing → **dasha / DBA**. Ashtakavarga strength → **ashtakavarga**. Day-by-day transits → **transit**.

## Known limits

* Pada-wise Gandmool results are published compilations that disagree; Moola's list was not cross-verified.
* Sade Sati uses whole-sign Saturn at 12:00 UT; strength refinements (Saturn's dignity, Ashtakavarga) are not applied.
* Mangal "age 28" relaxation and Gandanta classes by day/night birth are described in the knowledge base but not computed.
* Mangal rules for the 1st and 8th house sign exemptions were not verifiable and are omitted.
* Near a sign/nakshatra edge, the ayanamsa or a few minutes of birth time can flip a result: use `birth_time_sensitivity`.

## Tests

```bash
/workspaces/AI/.venv/bin/python mcp/Dosha/test/run_all.py
```

Hand-derived expectations (not copied from program output), exact-boundary regressions, polar/DST/range edge cases, and an end-to-end run over the real MCP stdio protocol.
