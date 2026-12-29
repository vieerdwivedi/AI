# Learning Project: LangChain / LangGraph Agents

A learning project that builds AI agents step by step on a local PC, with a professional structure.
Today it contains a console chat, local conversation storage, a **Dasha (Vedic astrology) MCP server**,
a **Dasha agent**, and an **orchestrator** that decides which agent should answer each message.

## How it fits together

```
 user ──► orchestrator.py ──► agents/core/graph.py (LangGraph)
                                  │
                         route node (LLM router)
                          │                 │
              picks an agent                none
                          │                 │
                 agent_<name> node      direct node (general chat)
                          │
              agents/dasha.py (Dasha agent) ──HTTP──► mcp/dasha (Dasha MCP server, PyJHora)
                                            runs SEPARATELY, default http://127.0.0.1:8000/mcp
```

- The **router** reads the conversation and the *description* of every registered agent, then picks one agent or `none`.
- A follow-up like "1990-05-15 10:30 Mumbai" after the Dasha agent asked for birth details goes back to the same agent.
- If no agent fits, the **direct** node answers as a normal assistant.
- Each agent keeps its own memory per conversation thread.

## Project structure

```
project/
├── .env                    # model config + API keys (never commit, never print)
├── Readme.md               # this file
├── progress.md             # running log of work, read this first when resuming
├── requirements.txt        # all dependencies (install manually, see Setup)
├── main.py                 # MAIN ENTRY POINT: console chat through the orchestrator, saved to SQLite per user id
├── orchestrator.py         # PLUGINS list + create_orchestrator(); also a simple console chat without a database
├── agents/
│   ├── dasha.py            # Dasha agent (LangGraph) + `dasha_plugin()` that plugs into the orchestrator
│   ├── core/
│   │   ├── llm.py          # chat model built from .env
│   │   ├── registry.py     # AgentSpec + AgentRegistry (the plug-in contract)
│   │   ├── nodes.py        # orchestrator nodes: router, direct answer, agent-node factory
│   │   └── graph.py        # builds the orchestrator graph (nodes + edges) and the Orchestrator class
│   ├── state/              # SQLite chat storage (createdb.py, chat.db); checkpoint.py is a placeholder
│   └── tests/              # try_* scripts and tests for agents
└── mcp/
    ├── dasha/              # Dasha MCP server (13 tools), engine, state, tests
    ├── DBA/                # DBA MCP server (24 tools): dasha timing; see DBA/Readme.md
    ├── panchang/           # Panchang MCP server (28 tools): daily Panchang, muhurtas, festivals, eclipses, calendar conversion; fully offline; see panchang/README.md; port 8008
    ├── bnn/                # BNN (Bhrigu Nandi Nadi) MCP server (41 tools): planet-to-planet rules with source tiers, transit windows; see bnn/Readme.md and bnn/progress.md; port 8007
    ├── kp/                 # KP (Krishnamurti Paddhati) MCP server (50 tools): Swiss Ephemeris + local KP tables, no web APIs;
                            # progress.md in this folder has the design, research notes and known gaps
    ├── yoga_catalogue/     # Yoga Catalogue MCP server (8 tools): 48 poses, 8 sequences, practice builder; see yoga_catalogue/Readme.md; port 8090
    ├── karma/              # Karma MCP server (26 tools): Sanchita / Prarabdha / Kriyamana-Agami, verified scripture passages, schools, debates;
                            # README.md and progress.md in this folder; default port 8060
    ├── mundane/            # Mundane Astrology MCP server (33 tools): ingress/eclipse/great-conjunction/cycle calculations, nation charts, Jyotisha Samhita
                            # (Nava Nayaka, Kurma Chakra, graha yuddha), sourced knowledge base with evidence caveat; README.md and progress.md here; default port 8120
    ├── lalkitab/           # Lal Kitab MCP server (24 tools): fixed-sign teva, pakka ghar, nine debts (rin), masnui planets, sleeping planets, 35-year cycle,
                            # Swiss Ephemeris chart casting; README.md and progress.md in this folder; default port 8080
    └── vastu/              # Vastu MCP server (30 tools): Vastu Shastra x Jyotish: 32 entrance padas, 16 zones, rooms, Ayadi, personal direction affinity,
                            # 4th house, household, griha pravesha / bhumi pujan muhurta; offline (Swiss Ephemeris); README.md and progress.md here; default port 8110
```

> The `mcp/` folder must **not** contain an `__init__.py` (it would shadow the official `mcp` SDK).
> Run the server as a script: `python mcp/dasha/main.py`.

## Setup

1. Create a `.env` with `MODEL_NAME`, `MODEL_PROVIDER`, `MODEL_TEMPERATURE`, `MODEL_MAX_TOKENS` and the API key
   for your provider (example: Gemini `gemini-2.5-flash`, provider `google_genai`).
   Optional: `DASHA_MCP_URL` (default `http://127.0.0.1:8000/mcp`) if the Dasha server runs elsewhere.
2. Install dependencies yourself in your virtual environment: `pip install -r requirements.txt`
   (the project tooling only edits `requirements.txt`, it never installs).

## Run

The **Dasha MCP server runs separately**. Start it first in its own terminal and leave it running:

```
python mcp/dasha/main.py --http                  # http://127.0.0.1:8000/mcp
python mcp/dasha/main.py --http --port 9000      # another port (then set DASHA_MCP_URL=http://127.0.0.1:9000/mcp)
```

Then, in a second terminal from the project root with the venv active:

| What | Command |
|---|---|
| **Main chat** (orchestrator + agents, saved to SQLite) | `python main.py` |
| Orchestrator console chat (no database) | `python orchestrator.py` |
| Dasha agent alone | `python -m agents.dasha` |
| Dasha MCP server (separate terminal, HTTP) | `python mcp/dasha/main.py --http [--host H] [--port P]` |
| Dasha MCP server (stdio, for clients that launch it) | `python mcp/dasha/main.py` |
| Dasha offline tests | `python mcp/dasha/test/test_dasha_offline.py` |
| KP MCP server (separate terminal, HTTP, port 8002) | `python mcp/kp/main.py --http [--host H] [--port P]` (env `KP_MCP_HOST` / `KP_MCP_PORT`) |
| KP MCP server (stdio) | `python mcp/kp/main.py` |
| BNN MCP server (separate terminal, HTTP, port 8007) | `python mcp/bnn/main.py --http [--host H] [--port P]` (env `BNN_MCP_HOST` / `BNN_MCP_PORT`) |
| BNN MCP server (stdio) | `python mcp/bnn/main.py` |
| BNN tests (437 checks, real Swiss Ephemeris) | `python mcp/bnn/test/run_all.py` (or each `mcp/bnn/test/test_*.py` on its own) |
| BNN server through a real MCP client | `python mcp/bnn/test/try_client.py` (stdio) / `--http` |
| Panchang MCP server (separate terminal, HTTP, port 8008) | `python mcp/panchang/main.py --http [--host H] [--port P]` (env `PANCHANG_MCP_HOST` / `PANCHANG_MCP_PORT`) |
| Panchang MCP server (stdio) | `python mcp/panchang/main.py` |
| Panchang tests (about 300 checks, incl. real protocol runs) | `python mcp/panchang/test/run_all.py` (`--fast` skips the slow files, `-f 04 07` picks files) |
| Matching MCP server (separate terminal, HTTP, port 8080) | `python mcp/Matching/main.py --http [--host H] [--port P]` (env `MATCHING_MCP_HOST` / `MATCHING_MCP_PORT`) |
| Matching MCP server (stdio) | `python mcp/Matching/main.py` |
| Matching tests (78 pytest checks incl. a real MCP protocol run) | `python mcp/Matching/test/run_all.py` |
| KP tests (566 checks, real Swiss Ephemeris) | `python mcp/kp/test/test_kp.py` |
| KP server through a real MCP client (stdio) | `python mcp/kp/test/try_client.py` |
| Agent <-> separate server test (no LLM) | `DASHA_MCP_URL=http://127.0.0.1:8765/mcp python -m agents.tests.test_dasha_http` (server started on that port first) |
| Orchestrator tests (no LLM calls) | `python -m agents.tests.test_orchestrator` |
| `main.py` flow test (temp DB, no LLM) | `python -m agents.tests.test_main_flow` |
| KP agent <-> KP server over HTTP (starts the server itself, no LLM) | `python -m agents.tests.test_kp_http` |

`main.py` asks for a user id, then starts a new conversation or resumes the latest one. The conversation id is the
orchestrator thread. On resume, earlier turns are loaded so the router has context; an agent's own memory (for example
saved birth details in the Dasha agent) lives in memory only and is not restored, so the agent may ask for it again.
A turn is saved only after it succeeds (a quota error leaves nothing half-saved).

Console commands in the orchestrator: `/new` (fresh conversation), `/agents` (list agents), `exit`.

If the Dasha server is not running, `main.py` / `orchestrator.py` stop at startup with a message that tells you the
command to start it. `--host 0.0.0.0` exposes the server to the network **without authentication**; keep the default
`127.0.0.1` unless you trust the network.

## KP server: tools and options
Tools by group (all facts and classical KP rules, never predictions; `lookup_place` is the only one that needs internet).
- **Reference:** `get_kp_sub_table`, `lookup_longitude`, `get_ayanamsa`, `list_event_types`, `get_house_themes`, `get_timezone_info`, `lookup_place`.
- **Natal chart:** `get_kp_chart` (`detail` basic / standard / full), `get_kp_summary`, `get_kp_report` (markdown), `get_significators`, `get_planet_significations`, `get_cuspal_sublord_analysis`, `get_cuspal_interlinks`, `judge_event`, `get_fortuna`, `compare_births`, `get_longevity_facts`, `get_kp_annual_chart`, `get_health_facts`, `get_career_facts`, `get_partnership_facts`, `get_child_sex_indicators` (rules side by side, no verdict).
- **Dasha / timing:** `get_kp_dasha`, `get_current_kp_dasha`, `get_dasha_significations`, `find_event_periods`, `analyze_joint_period`, `get_fruitful_significators`, `verify_event_day`, `find_double_transit`, `find_stations`, `find_transit_triggers`, `kp_judgment_workflow`.
- **Moment / horary:** `get_ruling_planets`, `get_ruling_planets_timeline`, `cast_horary_chart`, `judge_horary`, `get_transit_snapshot`, `find_boundary_changes`, `get_lagna_changes`, `rectify_birth_time`, `check_birth_time_rules` (Dutta RP Moon linkage + Rule of Origin), `rectify_birth_time_bosmia` (Bosmia RP method), `find_birth_date_candidates` (Bosmia day selection), `get_kp_matching` (Murthy's matching rule), `find_muhurta_windows`.
- **Options (`state.options`):** `ayanamsa` (KP_NEW default, KP_OLD, LAHIRI, RAMAN, LAHIRI_1940 = alias KP_UTOH, matches published example charts), `node_type` (mean default | true), `significator_method` (kp4level | four_step | six_fold), `include_type_e`, `retrograde_rule` (report_only | ksk_horary_cusp | strict), `cusp_orb_deg` + `cusp_proximity_apply`, `csl_extension` (off | own_bhava | sub_chain | both), `include_outer`, `significator_levels`.
- Schools disagree: every school-dependent rule is an option, the default is pure KP, and each output names the rule used. Details: `mcp/kp/progress.md`.

## Panchang server: daily Panchang, muhurtas and festival calendar
`mcp/panchang/` is a local, offline MCP server (28 tools, port 8008) for the five Panchang limbs with exact start/end times, sunrise/sunset/moonrise, lunar months (amanta and purnimanta, adhika masa),
Vikram/Shaka/Kali years, Rahu Kala and the other muhurtas, Choghadiya, Hora, lagna table, special yogas, Chandra/Tara balam, festivals and vratas (Ekadashi with Parana), eclipses with Sutak,
Hindu-date conversion, tithi birthdays, a muhurta finder and sankalpa text. Start it with `python mcp/panchang/main.py --http`. It is not yet connected to the orchestrator.
Validated against Drik Panchang; options, rules and known differences: `mcp/panchang/README.md`.

## DBA server: dasha timing
`mcp/DBA/` is a local MCP server (24 tools, port 8003) for dasha periods, uncertainty, other nakshatra dashas, event-rule
windows, rectification and rule backtesting. It states rules and facts, never predictions, and parts of its astronomy are
not yet verified. Start it with `python mcp/DBA/main.py --http` (env `DBA_MCP_HOST` / `DBA_MCP_PORT`). It is not yet
connected to the orchestrator. Options, limits and what it does not claim: `mcp/DBA/Readme.md`.

## BNN server: Bhrigu Nandi Nadi
`mcp/bnn/` is a local MCP server (41 tools, port 8007) for Bhrigu Nandi Nadi: planet-to-planet relations (same sign, trines, 7th, 3-11, 2-12), karakas, friend/enemy kartari,
sign exchanges, the Rahu-Ketu axis, event modules (marriage, children, career, education, siblings, parents, pilgrimage), and Jupiter/Saturn/Rahu/Ketu transit windows from the
Swiss Ephemeris. Every finding carries the rule id, its source and an evidence tier (A: Rao's text ... D: general Jyotisha); where schools disagree the choice is an option.
It states rules and facts only: no dasha, no longevity, no verdicts or probabilities. Charts come from birth data or from manual sign positions. Start it with
`python mcp/bnn/main.py --http` (env `BNN_MCP_HOST` / `BNN_MCP_PORT`). It is not connected to the orchestrator and no BNN agent exists yet. Details: `mcp/bnn/Readme.md`.

## Chakra server: chakra science knowledge base
`mcp/chakra/` is a local MCP server (25 tools, port 8040) on chakra science: the classical Ṣaṭ-cakra-nirūpaṇa system, parallels in other traditions,
the modern Western layer (kept separate and labelled), nāḍīs/prāṇa/kuṇḍalinī, practices, history, myth checks and a graded evidence map. Its bibliography
DOIs are checked against Crossref. It gives no medical advice and does not "read" a user's chakras. Start it with `python mcp/chakra/main.py --http`
(env `CHAKRA_MCP_HOST` / `CHAKRA_MCP_PORT`); tests: `python mcp/chakra/test/run_all.py [--online]`. It is not connected to the orchestrator. Details: `mcp/chakra/Readme.md`.

## Yoga Catalogue server: poses and sequences
`mcp/yoga_catalogue/` is a local, offline MCP server (8 tools, 4 resources, 1 prompt, port 8090) with a catalogue of 48 yoga poses (English and Sanskrit names, steps, benefits, cautions,
counterposes) and 8 curated sequences, plus `build_practice`, which composes a warm-up / main / cool-down / Savasana practice for a goal, level and duration (5-90 min).
General wellness information, not medical advice. Start it with `python mcp/yoga_catalogue/main.py --http` (env `YOGA_MCP_HOST` / `YOGA_MCP_PORT`); tests:
`python mcp/yoga_catalogue/test/test_yoga.py`, and through a real MCP client: `python mcp/yoga_catalogue/test/try_client.py [--http]`. It is not connected to the orchestrator.
Details: `mcp/yoga_catalogue/Readme.md`.

## Adding a new agent

1. Write the agent (for example `agents/finance.py`). Expose one async context manager that yields an `AgentSpec`
   (see `dasha_plugin()` in `agents/dasha.py`):
   - `name`: short lowercase id, for example `"finance"`
   - `description`: when to use it; **the router reads this**, so be specific about what it covers
   - `run(text, thread_id)`: async function returning the answer as text
2. In `orchestrator.py` import the plugin and add it to the `PLUGINS` list. Nothing else changes: the graph
   gets a node and an edge for it automatically, and both `main.py` and `orchestrator.py` pick it up.

## Rules this project follows

- Packages are never installed by tooling; only `requirements.txt` is edited.
- Secrets in `.env` are never printed.
- `progress.md` is updated after every step.

- `agents/config.env` is the ONE config file for every framework agent; `agents/<name>/` holds each agent (`prompt.md`, optional `tools.py`). Run one with `python agent-framework/run.py --agent <name>`. Current agent: `agents/lalkitab/` (Lal Kitab MCP on port 8080; see its README).
- `test/kp-agent/`: a KP astrology agent on the agent-framework that talks to the KP MCP server (`python test/kp-agent/run.py`; see its README).
