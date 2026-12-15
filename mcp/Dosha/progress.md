# Dosha MCP: progress

**Status: complete and tested (84 tests green).** Port 8100 (8080 and 8090 were already claimed by other servers).

## Scope decisions
* "Dosha" = Jyotish doshas (matches the rest of `mcp/`). Ayurvedic tridosha deliberately not covered.
* `Matching` (in progress by another session) owns Ashtakoota incl. Nadi/Bhakoot/Gana; `remedies` owns remedies. Dosha does neither and points to them, to avoid duplicate and possibly conflicting tables.
* No severity scores or verdicts. Each rule row carries a tier: classical / tradition / popular / computational.

## Research findings that shaped the design
* Kala Sarpa is absent from BPHS, Phaladeepika, Jataka Parijata, Saravali and Brihat Jataka -> tagged `popular`.
* Mangal: 5-house (North) vs 6-house (South) count; Moon/Venus references; secondary sources attribute cancellation verses inconsistently -> `tradition`, never `classical`.
* Kemadruma: BPHS definition excludes the Sun; nodes conventionally not counted; BPHS-style cancellations are `classical`.
* Gandanta: three published widths (pada 3deg20'; 5+3 ghatikas; 2+2 ghatikas) -> all implemented.
* A secondary source's Gana list looked wrong (Purva Phalguni as Rakshasa, Krittika missing); relevant only to Matching, noted here for the record.
* Two published per-pada Gandmool lists disagree -> both stored; Moola list not cross-verified.

## Bugs found by testing / probing (all fixed, all have regression tests)
1. Navamsa and nakshatra/pada used `x / span`, which drifts below the integer on exact boundaries (10deg = 3 x 3deg20' gave 2.9999999999999996). Now multiply-first.
2. Polar latitudes crashed (Placidus houses raise inside the polar circles). Only the ascendant is needed and is house-system independent (tested), so Porphyry is used; a polar warning is emitted.
3. Years outside the ephemeris range leaked raw `swisseph.Error`. Now validated (1000-2999) and library errors are wrapped.
4. Sade Sati 8-year lookahead could run past year 2999; now clamped.
5. A test of mine had a wrong hand derivation (Sagittarius 10deg is Cancer in navamsa, not Taurus): the code was right, the test was rewritten.

## Files
`dosha_core.py` data/helpers - `dosha_astro.py` ephemeris + `ChartState` - `dosha_engine.py` detectors - `dosha_knowledge.py` topics/sources - `dosha_server.py` 22 tools - `main.py` entry - `test/`.

## Ideas, not done
* Verify verse attributions against primary BPHS text and re-tier.
* Gandanta classes by day/night birth (needs sunrise), Mangal age-28 relaxation, Sade Sati strength (Ashtakavarga) via cross-MCP call.
