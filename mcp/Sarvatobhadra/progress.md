# Sarvatobhadra MCP: progress

Status: **complete** (12 tools, 114 tests passing, live HTTP check OK).

## Done
- [x] Research: Wikipedia grid, Rao ch.26 (Wikidot), Phaladeepika XXVI, Mansagari summaries, public calculators
- [x] `sbc_data.py`: 81-cell grid (28/16/20/12/5), Abhijit spans, letters, pairs, tithi/vara groups, special-nakshatra schemes
- [x] `sbc_chart.py`: Moment model (real, now, manual), Swiss Ephemeris, sunrise vara, DST warnings
- [x] `sbc_engine.py`: lines, three schools, nature/strength, names, references, analysis, scanning, comparison
- [x] `sbc_server.py` / `main.py`: FastMCP, stdio + streamable-http (port 8080)
- [x] Tests: grid, worked examples, engine, ephemeris, stdio protocol, `tests/try_client.py`
- [x] README, guide with sources and errata

## Decisions / open points
- Vowel glyph duplicates in the printed grid resolved by the clockwise dealing rule.
- Hasta letter list garbled in the source: only Na, Tha used. Revisit with a clean copy of Rao's text.
- Swift threshold 1.25x mean and the grade ladder are implementation choices (documented).
- Added in the second pass: lagna sign and `houses` references, Naidhana + spelling aliases for special stars, Rao ex.8-10 tests, fuzz test, true-node/ayanamsa/polar tests.
- Rao's text treats Moon and Mercury as plain benefics; defaults stay conditional, `always_benefic` rules reproduce Rao (documented in the guide).
- Possible later work: Kalachakra-style daily chart, house-cusp (bhava) vedha, Devanagari output option.
