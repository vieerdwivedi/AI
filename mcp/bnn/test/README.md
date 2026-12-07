# BNN tests

```bash
python mcp/bnn/test/run_all.py          # all suites, one line each (30-90 s)
python mcp/bnn/test/test_data_rules.py  # 130 checks, pure Python, no ephemeris
python mcp/bnn/test/test_rao_charts.py  # 79 checks, Rao worked-chart corpus (pure Python)
python mcp/bnn/test/test_transit.py     # 96 checks, Swiss Ephemeris: time zones, ingress dates, crossings, windows
python mcp/bnn/test/test_server.py      # 112 checks, every tool through FastMCP (in-process)
python mcp/bnn/test/test_robustness.py  # 11 checks, seeded random charts and birth data, invariants and speed
python mcp/bnn/test/try_client.py       # 9 checks, real MCP client over stdio
python mcp/bnn/test/try_client.py --http   # same over streamable-http (start main.py --http first)
```

| Suite | What it proves |
|---|---|
| `test_data_rules.py` | Tables are complete and consistent (positions reciprocal, 3 weight profiles cover 1-12, enemy table, karaka lookup, unique rule ids, every rule source exists). Manual chart validation. Rao chart 1 and chart 15 fixtures (exchange, order of contacts, siblings, five-factor reading, marriage promise, Jupiter-Venus ages 7/19/31/43/55). Kartari states (friendly, enemy, mixed, empty), one-friend rule, exaltation/debilitation notes, friendship option, hierarchy weights, parivartana swap, movement, node degrees, Bhrigu Bindu formula incl. wrap-around, progression. |
| `test_rao_charts.py` | 79 checks on 12 of R.G. Rao's worked charts (2, 5, 9, 24, 25, 27, 36, 37, 40, 41, 44, 60 and 79, plus charts 1 and 15 also in test_data_rules). Each check asserts something Rao says about that chart: exchanges, order of contacts, eldest or elder siblings, Jupiter alone on one side of the node axis, retro Rahu taking 6-7 years to reach the Sun, vacant houses next to Saturn, Mars in the 12th to Mercury. Also: relations, sequences, node axis, kartari and movement are invariant when every sign is rotated (12 charts x 3 rotations). Fixtures use only positions the text states in words; chart 27 Mars/Ketu is marked INFERRED. |
| `test_transit.py` | Time conversion (offset, fold, gap, pre-1906, bad zone). Lahiri ayanamsa, Rahu/Ketu opposition, nakshatra maths. Known ingress dates for Jupiter, Saturn, mean Rahu. Segment contiguity, exact-crossing round trip (0.01 degree), interval intersection and sweep, event signatures per gender, event window ranking, double-transit containment, Bhrigu Bindu transit hits, sign sensitivity. |
| `test_server.py` | All 41 tools through FastMCP with success and error cases; every rule id emitted exists in the register; every rule points to a real tool; overview lists exactly the registered tools; schema rejects unknown fields; no output claims a lifespan or date of death. |
| `test_robustness.py` | Seeded randomized invariants: 300 random manual charts through every rule/event function (no crash; weights symmetric; positions reciprocal; sequence lists each planet once; node-axis sides partition the planets; exchanges are truly mutual), 60 random birth data sets from 1800-2100 across 8 time zones and 6 ayanamsas, transit segment contiguity on random charts, and 100-year window speed. |
| `try_client.py` | A real MCP client lists 41 tools, calls eight of them, and sees tool errors arrive as `isError` with a clear message. |

Fixtures from Rao's text are only those whose planet positions are stated in words or forced by the text's own statements. Date checks use known published sidereal ingress dates with a 2-3 day tolerance.
