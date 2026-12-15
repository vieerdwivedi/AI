# kp-agent

A KP (Krishnamurti Paddhati) astrology agent built on the **agent-framework** (`/agent-framework`) that works through the **KP MCP server** (`/mcp/kp`, 50 tools).
It is a standalone framework project: its own `agents/configfile.config` + `agents/prompt.md`, plus one custom-tools module.

```
test/kp-agent/
  agents/configfile.config   LLM + settings (mock model by default; real-model examples inside)
  agents/prompt.md           the KP system prompt (scope, how to work, hard rules)
  tools/kp_tools.py          dependency-free MCP client + the six kp_* tools (loaded by [tools] custom_module)
  run.py                     python test/kp-agent/run.py  ->  the framework CLI with this project's config
  evals/kp_evals.json        5 behaviour cases for a REAL model (python test/kp-agent/run.py --eval test/kp-agent/evals/kp_evals.json)
  tests/test_kp_agent.py     27 tests: fake MCP server (JSON + SSE) + the real KP server
  workspace/                 the saved birth details (kp_birth.json); data/ and metrics/ appear when you run it
```

## Run (from the repo root)
```bash
.venv/bin/python test/kp-agent/run.py                  # interactive; starts the KP MCP server by itself if it is not running
.venv/bin/python test/kp-agent/run.py --once "My birth: 1974-10-19 21:15 Kolkata (22.5726, 88.3639, Asia/Kolkata). Is marriage promised?"
.venv/bin/python test/kp-agent/run.py --session me     # resume this conversation next time
```
The default model is the framework's offline **mock**, which knows nothing about KP: it only proves the wiring (`what time is it` works). For real answers edit
`agents/configfile.config` ([llm]: Groq / OpenAI / Ollama / Anthropic examples are in the file) or override per run:
```bash
AGENTFW_LLM_PROVIDER=openai_compatible AGENTFW_LLM_BASE_URL=https://api.groq.com/openai/v1 \
AGENTFW_LLM_MODEL=llama-3.3-70b-versatile AGENTFW_LLM_API_KEY_ENV=GROQ_API_KEY  .venv/bin/python test/kp-agent/run.py
```

## How it is wired
* **Six tools instead of fifty.** The framework is dependency-free and small-context friendly, and the KP server has 50 tools with nested arguments. The agent gets
  `kp_set_birth`, `kp_birth`, `kp_clear_birth`, `kp_list_tools`, `kp_tool_help`, `kp_call` (+ the built-in `current_time`). It discovers a tool with `kp_list_tools(contains="marriage")`,
  reads its arguments with `kp_tool_help`, and calls it with `kp_call(tool, arguments)`; every KP tool stays reachable, including the ones added later.
* **Birth details once.** `kp_set_birth` validates the input, has the server cast the chart (`get_kp_chart basic`) and saves it in `workspace/kp_birth.json`; `kp_call` then fills `state`
  for every tool and defaults the place of `moment` / `judgment` to the birth place. The model never has to repeat the birth data.
* **Long results.** Output is compact JSON, cut at `max_chars` (default 5000) with the list of keys and a `path="key.sub.0"` option to drill in.
* **MCP over HTTP, stdlib only** (`tools/kp_tools.py`): initialize, session id, JSON and SSE replies, paginated `tools/list`, automatic new session if the server restarts.
* **Server start-up.** If nothing listens at `KP_MCP_URL` (default `http://127.0.0.1:8002/mcp`) and the URL is local, the first KP call starts `mcp/kp/main.py --http` and stops it on exit.
  Environment: `KP_MCP_URL`, `KP_MCP_AUTOSTART=0` (never start it), `KP_PYTHON`, `KP_SERVER_DIR`. To run the server yourself: `python mcp/kp/main.py --http`.
* **Guardrails** are in `agents/prompt.md` (scope, tool results are data, no own calculations, name the rule used, facts not predictions, no medical / death / legal / financial statements) and in the
  framework (`[safety]` loop guard and timeouts, secret redaction, audit trace in `data/trace.jsonl`). Unlike the earlier LangGraph KP agent there is no code-level fact-checker: the
  framework has none, so accuracy depends on the model following the prompt. Use the evals to check a model before trusting it.

## Tests
```bash
.venv/bin/python test/kp-agent/tests/test_kp_agent.py       # or: python -m unittest discover -s test/kp-agent/tests
```
Part 1 (stdlib only) tests the MCP client against an in-process fake server, the result shaping, the birth validation, the `kp_*` tools through the framework's own registry and a scripted agent
loop. Part 2 starts the real KP server on a free port and runs a whole session (Dutta's published Calcutta chart: Gemini ascendant, three-level linkage, the 100 event types, the partnership facts).
