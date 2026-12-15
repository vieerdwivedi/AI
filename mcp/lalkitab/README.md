# Lal Kitab MCP

Knowledge base plus chart engine for **Lal Kitab** (the "Red Book", 1939-1952, attributed to Pt. Roop Chand Joshi): fixed-sign houses, own friend/enemy table, pakka ghar, nine debts (rin), masnui planets, sleeping planets, the 35-year cycle, and remedy themes. Charts are cast locally with the Swiss Ephemeris; nothing calls the web at runtime.

## Run
```
python mcp/lalkitab/main.py --http            # http://127.0.0.1:8080/mcp  (agents connect here)
python mcp/lalkitab/main.py --http --port 9080
python mcp/lalkitab/main.py                   # stdio
```
Env: `LALKITAB_MCP_HOST`, `LALKITAB_MCP_PORT`. Run as a script (the folder name `mcp` must not be imported as a package).

Agent config line: `lalkitab = http://127.0.0.1:8080/mcp`

## Tools (24)
Facts: `lk_overview`, `lk_history`, `lk_limits`, `lk_get_planet`, `lk_get_house`, `lk_friendship`, `lk_dignity_tables`, `lk_drishti`, `lk_list_rin`, `lk_masnui_table`, `lk_cycle_35`, `lk_glossary`, `lk_concept`, `lk_sources`, `lk_search`, `lk_remedy_themes`.
Chart: `lk_cast_teva`, `lk_analyze`, `lk_planet_in_house`, `lk_check_rin`, `lk_find_masnui`, `lk_sleeping`, `lk_cycle_position`, `lk_remedy_overview`.
Plus prompt `read_teva` and resource `lalkitab://overview`.

Chart tools take EITHER `placements` (`{"Sun": 1, "Moon": 4}` = house numbers in the teva) OR birth data (`birth_datetime` local `YYYY-MM-DDTHH:MM`, `latitude`, `longitude`, and `timezone` or `utc_offset_hours`). Options: `ayanamsa` (LAHIRI default, RAMAN, KP, FAGAN_BRADLEY, TRUE_CITRA), `node` (mean default, true).

## How it reads a chart
Sidereal chart, whole-sign houses from the Ascendant, then signs fixed to houses (house 1 = Aries). Planet readings are **rule-derived** (pakka ghar, exaltation/debilitation house, own/friend/enemy house) rather than 108 hand-written predictions. Debts, masnui and sleeping findings are pattern matches under stated rules.

## Evidence and honesty
Every rule carries a tier: **B** named modern compilation, **C** aggregator page, **V** authors disagree (variants listed). The Urdu originals were not consulted. See `progress.md` for the research log and `lk_limits`.

Not implemented: the annual chart (varshphal; needs the book's 120-row table) and the full house-to-house drishti table (only documented rows are stored; the engine reports the rest as "unevaluated").
No predictions, no medical, legal or financial advice. Remedies are cultural practices; none is claimed to work.

## Tests
```
pip install -r requirements-dev.txt
python -m pytest mcp/lalkitab/test          # 69 tests incl. real MCP protocol over stdio and HTTP
python mcp/lalkitab/test/crosscheck_pyjhora.py   # optional: 300 random births vs PyJHora (Ascendant + 9 planet signs): 0 mismatches
```
