# Lal Kitab MCP: progress

Started 2026-12-12. Local, deterministic MCP server (FastMCP; stdio and `--http`, default port 8080). Swiss Ephemeris for charts, no web calls at runtime.

## Plan
1. Research (done in this session, see log below).
2. Data layer `lk_data.py` (tables) + `lk_knowledge.py` (history, glossary, concepts, sources).
3. Engine `lk_engine.py` (chart casting, dignity, rin, masnui, sleeping, 35-year cycle).
4. Server `lk_server.py` + `main.py`.
5. Tests in `test/` (data integrity, engine, real MCP client over stdio).
6. README + root Readme entry + sample.env port.

## Research log (sources opened; none is the primary Urdu text)
* History/authorship: Wikipedia "Lal Kitab", dharmapedia, Saptarishis "Mystic Red Book". Five volumes 1939-1952 attributed to Pt. Roop Chand Joshi (1898-1982, Pharwala, Jalandhar); first four published through Girdhari Lal Sharma. Authorship/origin is disputed.
* Planet friend/enemy table: onlinejyotish Lal Kitab Lesson 2 and astrobix "Relationship of planets": same except Moon-Saturn (friend in astrobix, neutral in Lesson 2) and Sun->Ketu enemy for Ketu's list. Lesson 2 used as default, variants recorded.
* Pakka ghar / lordship / exaltation: astrobix "primary houses", astrosage LK general principles, onlinejyotish Lessons 9 and 10. Rahu/Ketu exaltation/debilitation houses vary (Rahu 3 or 6; Ketu 9 or 12; debilitated Rahu 9/12, Ketu 3/6).
* Rin (debts): astrosage (Pitru), astrobix debts article, instaastro, astropush, astromitra. Conditions agree for Pitru (Venus/Mercury/Rahu in 2,5,9,12), Matru (Ketu 4), Stri (Sun/Moon/Rahu 2 or 7), Ajanma (Sun/Venus/Mars 12), Swa (Venus/Saturn/Rahu/Ketu 5). Others vary by author; variants stored per rule.
* Masnui grah table: onlinejyotish Lesson 2 (one modern source; astrobix "Banavati grah" describes a different, partial scheme). Marked tier C.
* Drishti: Lal Kitab aspects belong to houses, not planets (onlinejyotish Lesson 4). Only some rows were readable (1->7 100%, 4->10 100%, 5->9 50%, 3->9 and 11 50%). Table stored as PARTIAL; engine never invents the rest.
* Sleeping planets/houses: Lesson 6 (planet sleeps when the house it aspects is empty; special 2nd/9th/10th rule; awakening planet per house).
* 35-year cycle: Lesson 9 + astromitra dasha page agree: Saturn 6, Rahu 6, Ketu 3, Jupiter 6, Sun 2, Moon 1, Venus 3, Mars 6, Mercury 2 = 35 years, starts with Saturn at age 1, repeats at 36 and 71.
* Varshphal: the book uses a fixed 120-row table (planets in a house move together). Aggregator pages that say "every planet advances one house per year" contradict their own worked example, so that formula is NOT implemented. The 120-row table could not be obtained -> not included (known gap).

## Decisions
* Planet-in-house readings are **rule-derived** (dignity + house owners + friendship) instead of 108 hand-written prose entries I could not verify. Curated textual principles are limited to ones read on astrosage.
* Everything carries an evidence tier: B = named modern compilation, C = commercial/aggregator page, V = variants disagree.
* No predictions, no medical/legal/financial advice, no "debts" framed as guilt.

## Status: DONE (2026-12-15)
* 24 tools + prompt + resource; `python mcp/lalkitab/main.py --http` serves on 8080.
* 69 pytest tests pass (data integrity, engine, MCP protocol over stdio and HTTP). Cross-check vs PyJHora: 300 random births, Ascendant and all nine planet signs, 0 mismatches (PyJHora charts use the TRUE node; compared with node="true").
* Root Readme updated. requirements.txt and requirements-dev.txt added (nothing installed by this work).
* Known gaps: varshphal (120-row table not obtained), partial drishti table, Rin rules with author variants, masnui table from one modern source.

## Agent (2026-12-21)
* `agents/lalkitab/` (prompt.md, evals.json, README.md) on the agent-framework; run `python agent-framework/run.py --agent lalkitab`.
* One shared config for ALL agents: `agents/config.env`. Framework changes: default config path, `--agent`, `[section:agent]` overrides, per-agent runtime folders, `[mcp]` servers + `agent-framework/mcp_bridge.py` (stdlib MCP client, autostart of local servers, JSON compaction/shrinking).
* Tests: 41 new tests in `agent-framework/tests/test_agents_mcp.py` (fake MCP server + the real Lal Kitab server); framework suite 171 tests, all pass; Lal Kitab MCP suite 69 pass.
* Not run with a real LLM (config ships with the mock provider, which cannot call tools); the 8 evals are for a real model.
