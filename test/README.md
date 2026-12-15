# How to use the agent framework

`/agent-framework` turns any chat LLM into an agent: it keeps the conversation inside the model's context window,
lets the model call tools (JSON in plain text, so it works with any model), plans multi-step work with a checklist and
progress bar, remembers facts across sessions, asks your permission for risky actions, and reports metrics.
It is plain Python 3.10+ with no dependencies. This guide takes you from zero to your own agent.

```
/workspaces/AI
├── agent-framework/          the framework (reference docs: agent-framework/README.md)
├── agents/configfile.config  the default config used by `python agent-framework/run.py`
├── metrics/                  where the default config exports metrics after every run
└── test/
    ├── README.md             this guide
    └── sample-agent/         a complete, working example agent ("Atlas") - read it next to this guide
```

## 1. See it work (2 minutes)

```bash
cd /workspaces/AI
python test/sample-agent/demo.py        # one run that uses all 14 tools; prints the plan, progress bar, memory, metrics
python test/sample-agent/run.py         # chat with the sample agent (type /help)
```
The sample uses an offline stand-in model (`provider = mock`) so it runs without an API key. In chat try:
`calc 6*7`, `plan: research; draft; review`, `remember my favourite colour is teal`, `recall colour`, `/metrics`.
You'll see the checklist and progress bar update live, tools being called, and memory being saved.

## 2. How it works

```
your message ─▶ prompt + current plan + relevant memories + chat history ─▶ LLM
      ▲                                                                       │
      │   tool result ◀── framework runs the tool ◀── {"tool":"x","args":{}} ◀┘
      └── repeats (at most max_steps times) until the model answers in plain text: that is the final answer
```

| part | what it does | where you control it |
|---|---|---|
| **config file** | one INI file holds every setting (model, tools, limits, paths) | `agents/configfile.config` |
| **prompt file** | the system prompt; the agent will not start without one | `agents/prompt.md` or `--prompt` |
| **tools** | functions the model can call: 4 built-in, 3 for planning, 3 for memory, `think`, plus your own | `[tools]`, `[planning]`, `[memory]` |
| **context window** | keeps the chat inside the model's limit: clips huge messages, summarizes old turns, drops as a last resort | `[context]` |
| **plan** | checklist the model creates and ticks off; shown as a progress bar | `[planning]` |
| **memory** | long-term facts, found again by relevance and put in the prompt each turn | `[memory]` |
| **safety** | approval before risky tools, timeouts, loop guard, per-run token/cost/time caps, secret redaction | `[safety]` |
| **events** | a stream of everything that happens, for your UI or logs | `agent.on(callback)` |
| **metrics / monitor** | counters, latency, cost, exported to files; optional live dashboard and alerts | `[metrics]`, `[monitor]` |

## 3. Build your own agent in 5 steps

**The one rule to remember:** the *project root* is the folder that contains `agents/`. Every relative path in the
config (prompt, memory, workspace, ...) is resolved from there.

### Step 1 - create the project

```
my-agent/
  agents/configfile.config
  agents/prompt.md
```
The smallest working config is two lines (everything else has a default):
```ini
[llm]
provider = mock
```
and `prompt.md` can be one line: `You are a helpful assistant.` Run it:
```bash
python agent-framework/run.py --config my-agent/agents/configfile.config
```
Runtime files appear in `my-agent/data/` (memory, sessions, plan status, audit trace) and `my-agent/metrics/`; add both
to that project's `.gitignore`.

*Shortcut:* `cp -r test/sample-agent test/my-agent`, then edit its config, prompt and tools. It works from any folder
two levels below the repo root; elsewhere, set `AGENTFW_HOME=/path/to/agent-framework`.

### Step 2 - write the prompt

Say who the agent is, how it should work, and when to use which tool. Short and concrete beats long. Example (the
sample agent's prompt does exactly this):
```
You are Atlas, a careful project assistant.
- For anything that takes three or more steps, make a plan first and keep it up to date.
- Use tools for facts and arithmetic instead of guessing.
- When asked to write something down, use write_note (it asks the user first).
```
The framework appends the tool list and how to call tools automatically; don't repeat that.

### Step 3 - pick a model

Edit `[llm]`:

| model | settings |
|---|---|
| OpenAI | `provider = openai_compatible`, `model = gpt-4o-mini`, `base_url = https://api.openai.com/v1`, `api_key_env = OPENAI_API_KEY` |
| Local (Ollama, LM Studio, vLLM ...) | `provider = openai_compatible`, `model = llama3.1`, `base_url = http://localhost:11434/v1`, `api_key_env =` (empty) |
| Anthropic | `provider = anthropic`, `model = <model id>`, `base_url = https://api.anthropic.com/v1`, `api_key_env = ANTHROPIC_API_KEY` |
| offline demo | `provider = mock` (understands only a few keywords; no tool use of its own) |

`api_key_env` is the **name** of an environment variable (`export OPENAI_API_KEY=...`); never put a key in the file.
Any setting can be overridden for one run without editing the file: `AGENTFW_<SECTION>_<KEY>`, e.g.
`AGENTFW_LLM_MODEL=gpt-4o python agent-framework/run.py --config ...`.

### Step 4 - choose and add tools

Turn built-ins on in `[tools] enabled` (comma separated): `current_time`, `calculator`, `list_files`, `read_file`
(the file tools are sandboxed to `[tools] workspace`, default `workspace/`). Planning, memory and `think` are
controlled by `[planning] enabled`, `[memory] enabled` and `[agent] think_tool`.

Add your own tool in a Python file and point the config at it:
```ini
[tools]
enabled = current_time, calculator, shout
custom_module = tools/my_tools.py
```
```python
# my-agent/tools/my_tools.py
def register(registry, workspace):          # `workspace` = the sandbox folder; `def register(registry):` also works
    @registry.register("shout", "Upper-case a text.", {"text": "what to shout"})
    def shout(text: str):
        return str(text).upper()            # return a string; raise an exception to report an error to the model
```
The model sees the name, description and argument list automatically. Keep tools fast (default `tool_timeout` is
30 s), validate their arguments (they come from the model), and keep file access inside `workspace`.
`test/sample-agent/tools/custom_tools.py` has three realistic examples (search, a write that needs approval, a counter).

### Step 5 - run it

Interactive: `python agent-framework/run.py --config my-agent/agents/configfile.config`
One shot: add `--once "your question"` (the answer goes to stdout; progress goes to stderr, hide it with `--quiet`).
From Python: see section 5.

## 4. Cheat sheet

**Command-line flags** (`python agent-framework/run.py ...`)

| flag | meaning |
|---|---|
| `--config PATH` | config file (default: `agents/configfile.config` next to the framework folder) |
| `--prompt PATH` | use this prompt file instead of `[agent] prompt_file` |
| `--session NAME` | save the conversation and resume it next time (`data/sessions/NAME.json`) |
| `--once "text"` | one question, print the answer, exit |
| `--quiet` | hide progress, thinking and tool lines |
| `--monitor`, `--monitor-port N` | start the live dashboard (see section 7) |
| `--metrics-out PATH`, `--metrics-format F` | write metrics here; formats `json`, `jsonl`, `prometheus` (comma separated) |
| `--eval cases.json`, `--eval-report PATH` | run eval cases (section 6) |

**Chat commands**

| command | does |
|---|---|
| `/plan [goal]` | show the checklist and progress bar; with a goal the agent plans and carries it out |
| `/progress` | progress bar only |
| `/think on\|off` | show or hide the agent's thinking |
| `/memory`, `/remember <text>`, `/forget <id>` | manage long-term memory |
| `/metrics [json\|prom]`, `/export [path]` | show metrics / write the metrics files |
| `/monitor` | dashboard URL and health (when started with `--monitor`) |
| `/stats`, `/reset`, `/help`, `/quit` | context usage; clear chat and plan (memory is kept); help; exit |

**Most-used config keys** (the shipped `agents/configfile.config` documents all of them)

| section | key settings |
|---|---|
| `[llm]` | `provider`, `model`, `base_url`, `api_key_env`, `temperature`, `max_output_tokens`, `max_retries` |
| `[context]` | `max_context_tokens` (set to your model's real window), `strategy` (`summarize`/`truncate`), `keep_last_messages` |
| `[agent]` | `prompt_file`, `max_steps` (default 8), `show_thinking`, `think_tool` |
| `[safety]` | `require_approval`, `tool_timeout`, `max_run_tokens`, `max_run_cost_usd`, `max_run_seconds`, `loop_limit` |
| `[memory]` | `enabled`, `memory_file`, `top_k`, `max_items`, `session_dir` |
| `[metrics]` | `export_path`, `format` (`json, prometheus` by default), `price_input_per_1k`, `price_output_per_1k` |
| `[monitor]` | `enabled`, `port`, `token_env`, `stall_seconds`, `alert_*` thresholds, `alert_file`, `alert_webhook` |

## 5. Use it from Python

```python
import sys
sys.path.insert(0, "agent-framework")                  # the framework is plain modules, no install needed
from agent import Agent
from config import load_config

cfg = load_config("my-agent/agents/configfile.config")
agent = Agent.from_files(cfg, session="demo",           # session: optional, saved and resumed
                         approver=lambda tool, args: True)   # decides for tools listed in [safety] require_approval
agent.on(lambda event: print(event["type"]))            # optional: follow everything that happens
print(agent.run("Plan a three-step study schedule."))   # returns the final answer (a string)

agent.progress()          # {'done': 2, 'total': 3, 'percent': 67, 'current': '...', ...}   or None
agent.progress_bar()      # '[#############-------] 2/3 67%'
agent.checklist()         # '[x] 1. ...\n[~] 2. ...\n[ ] 3. ...'
agent.metrics_snapshot()  # tokens, latency, per-tool stats, cost, context usage, plan, memory
agent.export_metrics()    # writes the files named in [metrics]; returns their paths
agent.cancel()            # from another thread: stop the current run at the next step
agent.reset()             # clear chat and plan (long-term memory is kept)
```
Provider failures (after retries) raise `llm.LLMError`; catch it if you don't want the exception to reach your user.
Without an `approver`, tools listed in `require_approval` are denied (the safe default).

**Events** (`agent.on(callback)`; each is a dict with `type`, `run` and:)

| type | extra keys |
|---|---|
| `run_start` / `run_end` | `input` / `ok`, `steps`, `seconds`, `tokens`, `error` |
| `llm_start` / `llm_end` | `label` / `label`, `ok`, `seconds`, `input_tokens`, `output_tokens`, `estimated` |
| `tool_call` / `tool_result` | `name`, `args` / `name`, `ok`, `result` |
| `plan` | `progress` (the same dict as `agent.progress()`) |
| `think` | `text` |
| `memory` | `action` (`add`, `inject`, `forget`) plus `id`/`text`/`count` |
| `approval` | `name`, `approved` |
| `loop`, `limit`, `repair` | `name`+`repeats`, `reason`, `attempt` (guards that fired) |
| `alert` | `key`, `severity`, `message` (from the monitor) |

**Your own model backend:** subclass `llm.LLMProvider`, implement `chat(messages) -> LLMResponse(text, input_tokens,
output_tokens)` (`messages` is a list of `{"role", "content"}`), and pass `provider=MyModel(cfg.llm)` to `Agent`.

## 6. Test your agent

**Unit tests without a model** - script the replies (a tool call is a JSON reply, anything else is the final answer):
```python
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, "agent-framework")
from agent import Agent
from config import Config
from llm import LLMProvider, LLMResponse

class Scripted(LLMProvider):
    def __init__(self, replies): self.replies = list(replies)
    def chat(self, messages): return LLMResponse(self.replies.pop(0))

with tempfile.TemporaryDirectory() as tmp:               # throw-away project: nothing touches your files
    agent = Agent(Config(root=Path(tmp)), "You are a test agent.", provider=Scripted([
        json.dumps({"tool": "calculator", "args": {"expression": "6*7"}}),
        "The answer is 42.",
    ]))
    assert agent.run("what is 6*7?") == "The answer is 42."
    assert agent.metrics_snapshot()["tools"]["by_name"]["calculator"]["calls"] == 1
```
`test/sample-agent/tests/test_agent.py` shows this against a full project (sandboxing, the approval gate, the CLI, the demo).

**Evals** - declarative cases you run against a real model to catch regressions in your prompt or tools:
```json
{"cases": [{"name": "uses the calculator", "input": "what is 6*7?",
            "expect_contains": ["42"], "expect_tools": ["calculator"], "max_steps": 3}]}
```
`python agent-framework/run.py --config my-agent/agents/configfile.config --eval cases.json` prints PASS/FAIL per case
(with steps, tokens, time) and exits 1 if any fails, so it fits CI. Checks: `expect_contains`, `expect_not_contains`,
`expect_tools`, `forbid_tools`, `expect_plan_percent`, `max_steps`, `max_tokens`; `"inputs": [...]` for multi-turn.
Each case runs on a fresh agent with throw-away memory, so evals never touch your real data.

**The framework's own tests:** `python -m unittest discover -s agent-framework/tests`

## 7. Watch it run: metrics and monitor

* **Metrics** are written after every run to the files named in `[metrics]` (default `metrics/metrics.json` and
  `metrics/metrics.prom`): LLM calls, tokens (estimated if the provider doesn't report them), latency avg/p50/p95/max,
  per-tool calls/errors, runs, cost, context usage, plan progress, memory size. `/metrics` shows the same in chat.
* **Monitor**: `python agent-framework/run.py --config ... --monitor` prints `http://127.0.0.1:8765/`, a live dashboard
  (health, current step, plan checklist, metrics, alerts, event log). The same server offers `/health` (200/503 for
  probes), `/status`, `/metrics` (Prometheus), `/events`, `/runs`, `/alerts`. It listens on localhost only unless you set
  `[monitor] token_env`. Alerts (stuck run, repeated failures, error rate, cost, context nearly full, guard triggers) go
  to the log, the audit trace, and optionally `alert_file` / `alert_webhook`.

## 8. Troubleshooting

| you see | cause and fix |
|---|---|
| `Config error: Config file not found` | wrong path; pass `--config path/to/agents/configfile.config` |
| `Config error: Prompt file not found` | create `agents/prompt.md` (relative to the project root) or pass `--prompt` |
| `Config error: Invalid value ... for [section] key` | a value has the wrong type; the message names the exact key |
| `LLM error: Environment variable 'X' ... is not set` | `export X=<your key>` in the shell that runs the agent |
| `LLM error: HTTP 401` / `404` | wrong key, model name, or `base_url` (OpenAI-compatible URLs usually end in `/v1`) |
| `(stopped after N steps without a final answer)` | the task needs more rounds: raise `[agent] max_steps`, or the model is looping |
| `[guard] blocked repeated call` | the model repeated the same tool call; rephrase the task, or use a stronger model |
| the model prints JSON but no tool runs | a tool call must be **only** `{"tool": "name", "args": {...}}`; invalid JSON gets two automatic retries, weak models may need a clearer prompt or a better model |
| `ERROR: the user did not approve running X` | `X` is in `[safety] require_approval`: answer `y` in the CLI, or pass an `approver` in code |
| `ERROR: path escapes the workspace` | file tools only see `[tools] workspace`; put the files there |
| `context still over budget` (log) | `max_context_tokens` is too small; the built-in instructions use roughly 700-800 tokens, so raise it or switch features off |
| `[monitor] could not start: Address already in use` | another program has the port: `--monitor-port 0` picks a free one |
| `[monitor] refusing to listen on a non-loopback host` | set `[monitor] token_env` to an env var holding a token before using another `host` |

## 9. Where to go next

* `test/sample-agent/` - the worked example; `demo.py` is a commented tour, `README.md` explains its design.
* `agent-framework/README.md` - full reference (context-window algorithm, memory, planning, safety, monitor endpoints).
* `agents/configfile.config` - every setting with comments.
* `agent-framework/*.py` - small, readable modules: `agent.py` (the loop), `context.py`, `planner.py`, `memory.py`,
  `safety.py`, `metrics.py`, `monitor.py`, `llm.py`, `tools.py`.
