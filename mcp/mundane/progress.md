# Mundane Astrology MCP: progress, research notes, verification

Status: **complete for the planned scope** (33 tools, 34 passing tests, stdio and streamable-http both exercised with a real MCP client).
Default port 8120 (8090 is yoga_catalogue; 8110 vastu).

## Design
- `md_astro.py` core (pyswisseph only; Moshier fallback), `md_events.py` event engine, `md_vedic.py`, `md_charts.py`, `md_knowledge.py`, `mundane_server.py`.
- Calculation results are astronomy; knowledge results carry sources. Server instructions tell clients to keep them apart and to carry the evidence caveat.
- Root-finding: sign-change scan on a signed angular function with wrap-around guards (`|g| < 90`), then bisection; Sun ingresses by Newton iteration then a +1 s nudge so the Sun reads inside the new sign.

## Verified against published values (tests)
- March equinox 2026 14:46 UTC; June solstice 21 Jun; Mesha Sankranti 14 Apr 2026 09:30 IST.
- Jupiter-Saturn conjunctions: 31 Dec 1980 (Libra, triple), 28 May 2000 (Taurus, earth), 21 Dec 2020 (0 Aquarius, air), 31 Oct 2040.
- Eclipses 2026: annular solar 17 Feb, total lunar 3 Mar, total solar 12 Aug, partial lunar 28 Aug; Saros neighbour of the Feb 2026 annular = 7 Feb 2008.
- Saturn-Neptune conjunction 20 Feb 2026 at 0 Aries; Saturn enters Aries Feb 2026; US (Sibly) Pluto return Feb/Jul/Dec 2022.
- Mean synodic periods: J-S 19.86 y, S-P 33.4 y, U-N 171 y, N-P 491 y.
- Ugadi dates 2023-03-22, 2024-04-09, 2025-03-30, 2026-03-19 (2026 is a kshaya Pratipada at Hyderabad sunrise: handled).
- Nava Nayaka 2023 (Raja Mercury, Mantri Venus) and 2025 (Raja Sun, Mantri Moon, Argha/Megha Sun, Sasya Mercury, Dhanya Mars, Rasa Venus, Nirasa Mercury) match published almanac values.
- India 1947 chart: Taurus (Vrishabha) lagna, Cancer Moon in Pushya, as widely published.

## Research notes (what was checked online)
- Western: Ptolemy Tetrabiblos II (triplicity-level regions, eclipse duration tradition), Lilly/Ramesey Astrologia Munda, Green 1911, Campion's Book of World Horoscopes, Greer, Dykes lectures.
- Barbault index definition (sum of ten pairwise separations among Jupiter-Pluto planets, 0-1800).
- Vedic: Brihat Samhita ch. 14 Kurma Vibhaga (Iyer translation and a 1893 summary), Atharvaveda-Parisishta 56 (Maejima and Yano 2010), Narada Samhita quotation, Drik Panchang and Astrogle Nava Nayaka rules.
- Evidence: Carlson 1985 (natal only), Ertel and Vidmar reanalysis; no controlled test of mundane astrology found.

## Known discrepancies and gaps (honest list)
1. **Nava Nayaka conventions disagree between almanacs.** For 2025, one web almanac gave Senadhipati = Saturn, we compute Sun by civil weekday (Saturn by sunrise weekday: the tool shows both and flags it). For 2026 one almanac snippet listed Mantri = Moon; we compute Mars (Mesha Sankranti was Tuesday 14 Apr 2026, 09:30 IST). I did not resolve this: it may be a different rule or an almanac error; check your local panchanga.
2. Samvatsara names follow the southern convention only; northern and astronomical (Brihaspati) reckonings are not implemented.
3. Kurma Chakra: nine nakshatra triads are complete; region lists only include names confirmed in sources (east, south-east, south, south-west, centre partially). West and north lists are empty on purpose.
4. Ptolemy: only the triplicity-level assignments I could read are entered; the north-east and south-west country lists are not.
5. Only seven founding charts, each with a reliability note; no Rodden-style verification beyond the stated basis. No city charts.
6. Not implemented: Sarvatobhadra mundane use (see `mcp/Sarvatobhadra`), progressions, solar-return style revolutions of nations, Saros series numbering (neighbour dates only), Vimshottari-style mundane dashas, rain tables of the Brihat Samhita.
7. Ephemeris is Moshier (no SE1 data files installed). Eclipse maxima are geocentric; local contact times come from Swiss Ephemeris local-circumstance routines.
8. Eclipse "traditional effect duration" uses the Ptolemaic hours-to-years/months rule as reported by later authors; the exact chapter reference was not verified.

## Maintenance
Run `cd mcp/mundane && ../../.venv/bin/python -m pytest test -q` after changes. Do not add `__init__.py` to `mcp/`.
