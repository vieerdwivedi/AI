# Vastu MCP: progress, design and research notes

## Status: complete (30 tools, 53 tests passing, verified over real MCP streamable-HTTP)

- [x] `vastu_data.py`: static tables (signs, Dikpala, 32 padas, nakshatras + groups, name syllables, Ayadi, muhurta tiers)
- [x] `vastu_chart.py`: `ChartState` (birth data or `manual_longitudes`), Swiss Ephemeris chart builder, sidereal helpers
- [x] `vastu_geometry.py`: bearing -> pada -> zone, entrance checks, mandala summary
- [x] `vastu_ayadi.py`: six Ayadi formulae, Tara Bala vs owner star, dimension suggester
- [x] `vastu_knowledge.py`: 22 rooms, plot rules, 16 remedies, glossary, sources, limitations
- [x] `vastu_engine.py`: direction scoring (home/work/study/puja), entrance, facing, rooms, 4th house, zone care, household, name fallback, Vimshottari, property timing
- [x] `vastu_panchang.py`: panchang, amanta lunar month + adhika, sunrise/sunset, Rahu Kala, muhurta evaluation and date finder, Rahu-mukha
- [x] `vastu_server.py` / `main.py`: FastMCP, stdio + streamable-http (port **8110**; 8080 is already used by lalkitab, matching and Sarvatobhadra)
- [x] Tests: data integrity, geometry, Ayadi (hand-computed), known festival dates, scoring audit (contributions sum to the score), edge cases, MCP layer, determinism
- [x] End-to-end: server started with `--http`, real MCP client listed 30 tools and called three of them

## Research notes: what was verified vs. what conflicts

| Topic | Finding | Handling |
|---|---|---|
| 32 outer pada effects | Brihat Samhita 53 table (via Bhat); side ordering starts at NW for N, NE for E, SE for S, SW for W | Used as-is; `tradition_note` where modern guides differ (Vitatha, Sugriva, Pushpadanta; NE-corner Shikhi/Diti vs "NE entrance is best") |
| 16 zones | Sources assign deities to zones inconsistently | **Derived**: 32 padas / 16 zones = 2 padas each, so the mapping is self-consistent and checkable. Intermediate-zone *uses* are labelled modern-school |
| Ayadi | Aya=(L*8) mod 12, Vyaya=(B*9) mod 10, Rksha=(L*8) mod 27, Yoni=(B*3) mod 8, Vara=(H*9) mod 7, Tithi=(H*9) mod 30 agree across sources | Implemented; remainder 0 counts as the divisor; Amsa omitted (formula not confirmed across sources). One source calls Ayadi numerology without building-science basis; this is stated in outputs |
| Hasta length | 1 hasta = 1.5 ft is common; regional values differ | Default 1.5 ft; `measure_basis` lets the user choose |
| Griha pravesha months | Magha, Phalguna, Vaishakha, Jyeshtha broadly agreed; Chaitra / Margashirsha / Kartika vary | preferred / disputed / avoid tiers; Chaturmasya + Pausha avoided |
| Months to START construction | Sources contradict each other (e.g. Shravana, Pausha, Magha) | Only Vaishakha, Phalguna, Margashirsha, Magha are "preferred"; most others `disputed` and scored neutral with a note |
| Nakshatra suitability | Classified by temperament group (Dhruva, Mridu, Kshipra, Chara, Ugra, Tikshna, Mishra) | Dhruva + Mridu preferred; Kshipra/Chara acceptable; Ugra/Tikshna/Krittika blocked; Vishakha acceptable |
| Rahu-mukha (where to start digging) | Sources conflict (some say NE, some SW) | Implemented as "traditional, low confidence"; always tells the user to confirm with a priest |
| Planet-direction pairing | Dikpala pairing (Sun E, Venus SE, Mars S, Rahu SW, Saturn W, Moon NW, Mercury N, Jupiter NE) vs digbala (Sun/Mars S, Moon/Venus N, Saturn W, Jupiter/Mercury E) | Both kept, for different purposes (zones vs planet strength) |
| West zone element | Space (MahaVastu-style) vs Water (Varuna) | Space shown with an explicit note |

## Design decisions

- **Auditable heuristics.** Personal direction scores are sums of itemised, labelled contributions (test: contributions sum to the raw score). Nothing is hidden in a model.
- **Classical baseline stays in charge.** Personal affinity is normalised to +-3 and added to a baseline; room recommendations never pick an `avoid` zone, sleeping never recommends North.
- **No chart without birth moment pretends to have one.** `manual_longitudes` works for direction tools (Chandra lagna fallback, stated in the output); `property_timing` refuses.
- **Disputed is a first-class result.** Conflicting traditions are surfaced (`disputed`, `tradition_note`), never silently resolved.
- **Honest framing in every personal tool**: `disclaimer` field; `vastu_sources` lists limitations including the lack of empirical evidence.

## Bugs found and fixed while building

- Vishakha was missing from the nakshatra group table (import crash) -> added as Mishra, acceptable.
- Docstring written as `"""doc""" + STATE_HELP` silently produced tools with no description -> `tool` decorator appends the state help instead; a test asserts every tool has a description.
- 5th/9th lord direction scored twice in `direction_scores` -> duplicate branch removed.
- NE nearest-auspicious-pada list lost N5 Soma on a tie -> default now returns 3.
- R1 treated a 4th lord in the 11th as kendra/trikona -> house set corrected to 1,4,5,7,9,10.
- `property_timing` returned nothing when only the 4th lord's own antardasha applied -> added a `mild` tier.
- Default port 8080 collided with three existing MCPs -> moved to 8110.

## Known gaps / ideas

- Ayadi **Amsa** not implemented (no confirmed formula across sources).
- Inner-ring (13) devata *placement* of the 81-pada mandala is summarised by count only, because texts differ.
- Muhurta ignores Panchaka, Dagdha/Yamaghanta/Gulika, eclipses and regional calendar variants (purnimanta, Tamil/Malayalam solar months).
- No agent plug-in (`agents/vastu.py`) yet; the server is standalone like most sibling MCPs.
- Vastu for apartments (floor, lift, balcony) and offices/shops has only the generic room table.
- Possible next step: floor-plan input (polygon + door coordinates) so the server can compute zones and padas from coordinates directly.
