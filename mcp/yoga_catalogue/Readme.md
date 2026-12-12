# Yoga Catalogue MCP

A local, offline MCP server with a catalogue of **48 yoga poses** and **8 curated sequences**, plus a practice builder. No web APIs at run time, no randomness, no stored sessions.

- **48 poses** in 13 categories, each with English and Sanskrit name, aliases, body focus, goals, benefits, **cautions**, step-by-step cues, counterposes and a typical hold time
- **8 sequences** (Sun Salutation A, Morning Wake-Up, Desk Worker Relief, Evening Wind-Down, Core and Balance, Hip Opening Flow, Gentle Back Care, Beginner Foundation)
- **8 tools**, 4 resources (2 fixed, 2 templates), 1 prompt; stdio and streamable-HTTP transports
- **15 offline tests** plus a real-MCP-client smoke test (stdio and HTTP)
- Folder: `/workspaces/AI/mcp/yoga_catalogue/` | server name: `yoga-catalogue` | default port **8090**

> General wellness information, not medical advice. Check with a doctor or qualified teacher first if you are pregnant, injured, or have a medical condition.

## Run

```bash
python mcp/yoga_catalogue/main.py --http                 # http://127.0.0.1:8090/mcp
python mcp/yoga_catalogue/main.py --http --port 9090     # another port
python mcp/yoga_catalogue/main.py                        # stdio (client launches it)
```

Run it as a script, not `python -m`, so the folder name `mcp` does not shadow the MCP SDK. Needs only the `mcp` package.
Environment overrides: `YOGA_MCP_HOST`, `YOGA_MCP_PORT`.

## Tools

| Tool | Purpose |
|---|---|
| `list_categories` | Categories (with counts), difficulty levels, supported goals |
| `list_poses` | Filter by `category`, `difficulty`, `focus` (body area), `goal`, `limit` |
| `search_poses` | Ranked keyword search over names (English/Sanskrit), body areas, goals, benefits |
| `get_pose` | Full detail. Accepts slug, English or Sanskrit name, alias; tolerates small typos |
| `get_counterposes` | Gentle follow-up poses for a given pose |
| `list_sequences` / `get_sequence` | Curated sequences, filterable by goal and level |
| `build_practice` | Compose warm-up / main / cool-down / Savasana for `goal`, `level`, `duration_minutes` (5-90) |

Resources: `yoga://poses`, `yoga://pose/{slug}`, `yoga://sequences`, `yoga://sequence/{slug}`. Prompt: `plan_practice(goal, level, minutes, limitations)`.

Goals: `energize, relax, flexibility, strength, balance, back_care, hips, stress_relief, sleep, posture, focus`.
Categories: `standing, balance, seated, forward_bend, backbend, twist, inversion, arm_balance, core, hip_opener, mobility, supine, restorative`.

Invalid input (unknown pose, category, goal, out-of-range duration) comes back as a clean tool error with the valid options, never a stack trace.

## How `build_practice` works

Deterministic, rule-based:

1. Poses above the requested level are excluded; flow-only transitions (Halfway Lift, Chaturanga, Upward Salute) are never used as standalone holds.
2. Warm-up (mobility, seated) -> main (standing, balance, core, arm balance, inversion, backbend) -> cool-down (forward bends, hips, twists, supine, restorative) -> Savasana, with time budgets of 20 / 45 / 35 % of the available time.
3. Goal-matching poses come first, then others top up the budget. For calming goals (`relax`, `sleep`, `stress_relief`) energizing, core and standing work is never used as filler.
4. Holds are stretched to use spare time (up to 2x, 3x for calming goals); Savasana gets 1-5 minutes.
5. Long practices at beginner level (roughly 60 min and up) can run out of poses: the result then carries a `note` instead of padding.

## Files

| File | What |
|---|---|
| `main.py` | entry point (`--http`, `--host`, `--port`) |
| `yoga_server.py` | FastMCP tools, resources, prompt |
| `yoga_engine.py` | lookup, search, filters, sequence builder (no MCP dependency) |
| `yoga_data.py` | the poses and sequences (pure data) |
| `test/test_yoga.py` | data integrity, engine, and the real FastMCP object in-process |
| `test/try_client.py` | server through a real MCP client (stdio, or `--http`) |

## Tests

```bash
python mcp/yoga_catalogue/test/test_yoga.py
python mcp/yoga_catalogue/test/try_client.py          # stdio
python mcp/yoga_catalogue/test/try_client.py --http   # streamable-http
```

## Adding a pose or sequence

Append a `_p(...)` entry to `POSES` (or a `Sequence(...)` to `SEQUENCES`) in `yoga_data.py`. The tests check that slugs are unique, that every counterpose and sequence step
resolves to a real pose, that every pose has cautions, and that categories, levels and goals are valid.
