# Matching MCP (Kundli Milan)

Local, stateless MCP server for Vedic marriage matching. It applies the traditional rule tables as written, shows which table or rule it used,
and gives no verdict on whether a marriage should happen.

- **North Indian Ashtakoota / Guna Milan** (36 points): Varna 1, Vashya 2, Tara 3, Yoni 4, Graha Maitri 5, Gana 6, Bhakoot 7, Nadi 8, with Nadi / Bhakoot / Gana dosha flags
  and named cancellation rules (each with a source tier). The total is shown as scored and as "if applicable cancellations restore full points".
- **South Indian Dashakoota** (ten poruthams): Dina, Gana, Mahendra, Stree Deergha, Yoni, Rasi, Rasyadhipati, Vasya, Rajju, Vedha (Rajju and Vedha marked critical).
- **Mangal (Kuja) dosha**: Mars from Lagna, Moon and Venus, seven named cancellation rules, pair statement.
- **7th house facts**, **Vimshottari dasha / dasha sandhi** check, **partner-star search** over all 108 Moon padas, **variant comparison**.

Research notes, source quality and known disagreements between published tables: `RESEARCH.md`. Build log: `progress.md`.

## Run
```
python mcp/Matching/main.py --http [--host H] [--port P]   # default http://127.0.0.1:8080/mcp (env MATCHING_MCP_HOST / MATCHING_MCP_PORT)
python mcp/Matching/main.py                                # stdio
python mcp/Matching/test/run_all.py                        # tests (pytest, real Swiss Ephemeris, real MCP protocol run)
```
Run it as a script (not `python -m`): the folder called `mcp` would otherwise shadow the MCP SDK. `--host 0.0.0.0` has no authentication.

## A person
Every tool takes `PersonInput` objects. Give exactly one Moon source:

| Source | Fields |
|---|---|
| Birth data | `date_of_birth`, `time_of_birth`, `latitude`, `longitude`, `timezone` (IANA) or `timezone_offset_hours`; optional `ayanamsa` (LAHIRI default, RAMAN, KP, ...), `node` |
| Moon longitude | `moon_longitude` (sidereal degrees) |
| Moon star | `moon_nakshatra` (name or 1..27) + `moon_pada` (or `moon_sign` when the star spans two signs) |

Mangal dosha and 7th-house tools need a chart: birth data, or `manual_lagna` + `manual_planets` (planet -> sign) with a Moon star. Birth data also settles the
Sagittarius/Capricorn half-sign used by Vashya; with only a star, a pada that straddles the 15 degree line is flagged ambiguous with both possible scores.

`bride` / `groom` are the roles used by the published tables (several are directional). `both_orientations=true` shows what changes when swapped.

## Tools (13)
`moon_position`, `ashtakoota`, `dashakoota`, `mangal_dosha`, `mangal_dosha_pair`, `seventh_house`, `full_matching_report`, `compare_variants`, `find_compatible_stars`,
`dasha_compatibility`, `explain_koota`, `nakshatra_lookup`, `list_sources`.

## Options (where published sources disagree)
`vashya_table` common | astroyogi; `gana_table` classical | symmetric; Mangal `houses` standard | without_second and `references` lagna_moon_venus | lagna_moon | lagna;
Dashakoota `dina_extra_counts`, `stree_deergha_threshold` (7, 13 or 15 are all quoted), `rasi_exception`, `neutral_lords_agree`.

## Limits
Moon-position rules only; no Navamsa matching score, no Papasamya weights (sources give conflicting values), Abhijit is not used. The "age 28" Mangal idea is folk
tradition and is not applied. Rule statements come from modern summaries of classical verses, not the verses themselves. Nadi / health remarks are tradition, not medical findings.
