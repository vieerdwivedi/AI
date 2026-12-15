# Sarvatobhadra Chakra MCP

An MCP server for the **Sarvatobhadra Chakra** (सर्वतोभद्र चक्र), the 81-cell (9x9) transit/muhurta diagram of Hindu astrology. It places the 28 nakshatras
(Abhijit included), 16 vowels, 20 akshara cells, 12 rasis and the 5 tithi groups (with weekdays) in one grid. A transiting graha standing in a border nakshatra
casts *vedha* (piercing) lines through the grid; the reading is whether they strike the native's own points: janma and special nakshatras, rasi, first letter and vowel
of the name, janma tithi and vara.

Built on Swiss Ephemeris (sidereal, Lahiri by default). Every judgement is a classical **timing caution, not a prediction**.

## Run

```bash
pip install -r mcp/Sarvatobhadra/requirements.txt
python mcp/Sarvatobhadra/main.py --http          # http://127.0.0.1:8080/mcp   (env: SARVATOBHADRA_MCP_HOST / _PORT)
python mcp/Sarvatobhadra/main.py                 # stdio
```
Run it as a script, not `python -m` (the folder name `mcp` would shadow the MCP SDK). `--host 0.0.0.0` has no authentication.

## Tools (12)

| Tool | Purpose |
|---|---|
| `sarvatobhadra_guide` | Method, schools, rules, limits, errata, sources (optional `topic`) |
| `get_sbc_grid` | The full 9x9 grid, ring structure, counts |
| `find_sbc_cell` | Locate a nakshatra, sign, weekday, tithi, vowel or akshara |
| `get_vedha_lines` | Raw front/left/right lines from a nakshatra, or what a graha strikes in a school |
| `get_sbc_transit` | Sky of a moment on the chakra: positions, nature, strength, lines, struck cells |
| `get_natal_references` | Native's points from a birth moment (janma/special nakshatras incl. Naidhana, rasi, lagna sign, chosen houses, tithi, vara, name, karma/dhana tithi) |
| `analyze_transit_vedha` | Core reading: who pierces which natal point, status per point, overall grade |
| `check_muhurta` | The same for a chosen start time, plus the muhurta's own tithi and vara |
| `scan_vedha_calendar` | Windows in time when a graha pierces the native's points |
| `name_to_akshara` | First akshara/vowel of a name and where they sit, with pairs |
| `get_special_nakshatras` | Janma, Karma, Sanghatika... from the janma star (two published schemes) |
| `compare_vedha_schools` | The three schools side by side for one sky |

A moment is `{date, time, timezone|utc_offset, latitude, longitude}`, or `{now: true}`, or manual sidereal longitudes (`manual_longitudes`, optional `manual_motion`, `manual_weekday`, `manual_lagna`).
With a natal place the lagna sign is a reference automatically, and `houses: [5, 10]` adds those houses' signs (whole-sign from the lagna).

## Schools of vedha (the literature disagrees)

* `all_three` (default): Rao / Jagannatha Hora, every graha pierces front, left and right lines and every cell on them.
* `classical_single`: Phaladeepika, one line by motion (retrograde right, swift left, mean front; Sun/Moon left, Rahu/Ketu right); front line strikes only the far nakshatra; sides skip tithi/vara cells.
* `predominance`: all lines, motion decides which predominates; luminaries never backward, nodes never forward.

Rao's own text calls Moon and Mercury plain benefics: `moon_rule=always_benefic` + `mercury_rule=always_benefic` reproduces that.
Options: Moon rule (`tithi_band`, `paksha`, `always_benefic`), Mercury rule (`with_malefic`, `always_benefic`), special-nakshatra scheme (`phaladeepika_28`, `rao_27`).
Strength: retrograde x2 (true planets), exalted x3, debilitated x0.5; a benefic vedha can offset a malefic one.

## Verification

The grid was transcribed from the printed chakra and checked against worked examples (Rao ch.26 examples 7-10, Phaladeepika's Mrigashira nine points) and a public calculator's
Dec 2026 positions. `pytest mcp/Sarvatobhadra/tests` runs 114 tests (grid, geometry, Rao's examples 7-10 in full, engine, lagna/houses, ephemeris options, a seeded fuzz of random skies, stdio protocol). `tests/try_client.py` is a live HTTP check.

## Limits

Implementation choices not fixed by the classics: swift = speed > 1.25 x mean motion; the grade ladder; combined strength multipliers; phonetic reading of Latin names (d/t dental; override with `akshara`/`svara`).
The Hasta letter list in Rao's text is garbled in the available copy, so only the two clearly printed letters are used. Weekday is sunrise-based when latitude/longitude are given. See `sarvatobhadra_guide`.
