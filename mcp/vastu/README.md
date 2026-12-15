# Vastu MCP (Vastu Shastra x the astrology of a person)

A local [Model Context Protocol](https://modelcontextprotocol.io) server that joins **Vastu Shastra** (the traditional science of dwellings) with
**Jyotish** (Vedic astrology): given a person's birth chart it relates directions, entrance, rooms, dimensions and timing of a home to that chart, and it
also works as a plain Vastu reference with no birth data at all.

Free and offline: Swiss Ephemeris (`pyswisseph`) for the sky + classical rule tables in Python. No web APIs, no keys.

> **Read this first.** Vastu and Jyotish are traditional belief systems. There is no controlled evidence that room direction, Ayadi numbers or muhurta
> change health, wealth or relationships. The server returns *traditional rules with their sources and where schools disagree*; it makes no predictions and
> is not engineering, legal or financial advice. See `vastu_sources` and the Limitations section.

## Run

```bash
pip install -r requirements.txt
python main.py                    # stdio, for MCP clients that launch the server (Claude Desktop, Claude Code, Cursor ...)
python main.py --http             # standalone: http://127.0.0.1:8110/mcp  (--host / --port, or VASTU_MCP_HOST / VASTU_MCP_PORT)
```

Run it as a script (`python main.py` or `python mcp/vastu/main.py`), **not** `python -m`, so the parent folder name `mcp` cannot shadow the MCP SDK.

Claude Desktop / Claude Code (stdio):

```json
{ "mcpServers": { "vastu": { "command": "python", "args": ["/path/to/AI/mcp/vastu/main.py"] } } }
```

## Tools (30)

**Knowledge, no birth data**

| Tool | What it does |
|---|---|
| `vastu_overview` | Purpose, workflow, source tiers, limitations |
| `list_zones`, `explain_zone` | 8 Dikpala directions + 16 zones (each = 2 outer padas) + centre: deity, planet, element, themes, rooms ideal/avoid |
| `planet_direction_map` | Dikpala pairing, digbala, sign directions, with the Ketu caveat |
| `get_mandala` | Vastu Purusha Mandala summary (81 = 45 devatas: 32 outer + 13 inner; 64; 9) |
| `list_entrance_padas`, `check_entrance` | The 32 outer padas with Brihat Samhita (ch. 53) door effects; locate a door by bearing, by side+pada, or by side+offset+frontage |
| `room_guide`, `check_room_layout` | Ideal / acceptable / avoid zones for 22 rooms; rate a whole layout (16-zone names judged between their two neighbours) |
| `plot_guidance` | Shape, length:breadth ratio, slope, extensions, cuts, road side |
| `get_remedies` | Structural fixes first, symbolic ones clearly labelled |
| `ayadi_calculate`, `ayadi_suggest_dimensions` | Aya, Vyaya, Rksha, Yoni, Vara, Tithi; Tara Bala of the Rksha against the owner's birth star; nearest passing dimensions |
| `explain_term`, `vastu_sources` | Glossary; sources per rule family with reliability tier |

**Person tools (pass the owner's birth `state`)**

| Tool | What it does |
|---|---|
| `get_birth_profile` | Lagna, Moon, nakshatra, planets with house / dignity / combustion / digbala, house lords |
| `get_personal_directions` | Ranked direction affinity (`focus`: home, work, study, puja), every contribution listed with its reason |
| `recommend_main_entrance` | Classical baseline + personal affinity, with nearest auspicious padas per direction |
| `recommend_facing` | Sleeping head direction, work / study facing, worship facing |
| `recommend_rooms_for_person` | Rank the classically permitted zones of each room by personal affinity |
| `analyze_fourth_house` | 4th sign, lord, occupants, aspects, Mars as bhumi karaka, rule-tagged indications (R1..R12) |
| `get_zone_care_for_person` | Zones needing care (debilitated / combust / dusthana planet, node in kendra) and supported zones |
| `check_house_for_person` | One report: entrance pada + personal fit, room layout, Ayadi, prioritised fixes |
| `analyze_household` | Role-weighted merge of several charts into one entrance ranking + bedroom zone per member |
| `property_timing` | Vimshottari windows of the 4th lord / occupants (primary) and Mars / 11th lord (secondary) + Jupiter activating the 4th |
| `vastu_by_name` | Fallback when birth time is unknown: naam-nakshatra, rashi, directions (low confidence) |

**Muhurta (pass the house's `place`: timezone, latitude, longitude)**

| Tool | What it does |
|---|---|
| `get_panchang` | Tithi, nakshatra, karana, vara, amanta lunar month (adhika flag), sunrise/sunset, Rahu Kala, rising sign |
| `check_muhurta` | Judge one moment for `griha_pravesha`, `vastu_puja`, `bhumi_pujan`, `shilanyasa`, `construction_start`; with `owner`: Tara Bala and Chandra Bala |
| `find_muhurta_dates` | Scan up to 400 days for candidate dates and time windows, best first |
| `foundation_start_corner` | Traditional Rahu-mukha rule for the corner to start digging (low confidence, sources differ) |

### Birth `state`

```json
{ "name": "Asha", "date": "1990-05-15", "time": "10:30", "latitude": 19.076, "longitude": 72.8777,
  "timezone": "Asia/Kolkata", "ayanamsa": "LAHIRI", "node_type": "mean" }
```

`utc_offset` (hours east) may replace `timezone`. Without a birth time, pass `manual_longitudes` (sidereal degrees for Sun..Saturn and Rahu, Lagna optional);
house-based tools then use the Moon as reference (Chandra lagna) and say so. Ayanamsas: LAHIRI (default), RAMAN, KP, TRUE_CITRA, FAGAN_BRADLEY, YUKTESHWAR.

## How it works (and what is NOT classical)

* **Classical**: the 32 outer pada effects (Brihat Samhita 53, via Bhat), Ayadi formulae, sign directions / digbala / dignity (BPHS), Dikpala-planet pairing.
* **Derived**: the 16-zone ring. The 32 outer padas run clockwise from the NW corner, 11.25 degrees each, so every 22.5-degree zone is exactly two padas.
* **Modern school**: intermediate-zone uses (NNE, ENE, ...), the room tables as commonly taught.
* **Heuristic (not a classical algorithm)**: `get_personal_directions` adds weighted, fully itemised contributions: Lagna sign direction (+3), Moon sign (+3),
  Lagna lord and 4th-sign/4th-lord directions, Moon-sign / nakshatra lords, strong planets (+1), weak planets (-1), digbala (+1), with different house sets for
  work (10th), study (5th) and puja (9th). Scores are normalised to +-3 and combined with a classical entrance baseline. Each contribution carries its reason, so
  you can disagree with any line.
* **Muhurta** ratings combine month tier (preferred / disputed / avoid), tithi, nakshatra group (Dhruva, Mridu preferred; Ugra, Tikshna avoided), weekday,
  karana (Vishti), Rahu Kala, rising-sign quality, Guru/Shukra asta, Kharmas, and with an owner Tara Bala + Chandra Bala. Months for *starting construction*
  are marked `disputed` because the sources conflict. Lunar months are amanta (named by the Sun's sidereal sign at the starting new moon).
* Verified against known dates: Ugadi 2026-03-19 = Chaitra Shukla Pratipada, Basant Panchami 2026-01-23 = Magha Shukla Panchami, Diwali 2026-11-08 = Ashwin Amavasya.

## Limitations

1. No empirical evidence supports Vastu/Jyotish effects; Ayadi is numerology on dimensions.
2. Schools disagree (Vitatha, Sugriva, months for foundation, Rahu-mukha, the West zone's element); disputed items are flagged, not hidden.
3. Traditions assume India (northern hemisphere, Lahiri sidereal); directions are not mirrored for the southern hemisphere.
4. Birth-time accuracy matters: the lagna and 4th house change about every 2 hours. `vastu_by_name` is low confidence.
5. Muhurta windows are sampled (about 20 minutes) between sunrise and ~7 hours later; confirm the final muhurta with a priest or a local panchang.
6. Do not replace structural safety, building codes or professional advice with this output.

## Files

| File | Role |
|---|---|
| `main.py`, `vastu_server.py` | Entry point; FastMCP tool definitions (30 tools) |
| `vastu_data.py` | Static tables: signs, dikpala, 32 padas, nakshatras, name syllables, Ayadi, muhurta tiers |
| `vastu_chart.py` | `ChartState` model, Swiss Ephemeris chart builder, sidereal helpers |
| `vastu_geometry.py` | Bearing -> pada -> zone, entrance checks, mandala layout |
| `vastu_ayadi.py` | Ayadi formulae, Tara Bala, dimension suggester |
| `vastu_knowledge.py` | Rooms, plot rules, remedies, glossary, sources, limitations |
| `vastu_engine.py` | Personal engine: direction scoring, 4th house, household, name fallback, Vimshottari, property timing |
| `vastu_panchang.py` | Panchang, lunar month, sunrise/Rahu Kala, muhurta evaluation and date finder |
| `tests/test_vastu.py` | 53 tests (`pip install -r requirements-dev.txt && python -m pytest tests`) |
| `progress.md` | Design, research notes, source conflicts, known gaps |
