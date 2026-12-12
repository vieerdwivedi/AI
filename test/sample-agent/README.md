# Atlas - a sample agent built on /agent-framework

A small project assistant that works with the files in `workspace/`: it plans multi-step jobs (checklist + progress
bar), searches and reads files, does arithmetic, saves notes (after asking you), and remembers facts across sessions.
Everything below is the framework's own machinery; this folder only adds a config, a prompt, three custom tools and
some sample files.

```bash
python test/sample-agent/demo.py          # 1. offline tour: one run that uses ALL 14 tools (start here)
python test/sample-agent/run.py           # 2. the real agent, interactive (/help for commands)
python test/sample-agent/run.py --once "calc 6*7"
python test/sample-agent/run.py --monitor # live dashboard at http://127.0.0.1:8765/
python -m unittest discover -s test/sample-agent/tests    # 13 tests
```

## Layout

```
agents/configfile.config   every setting: model, tools, memory, safety, metrics, monitor   <- edit this
agents/prompt.md           Atlas's system prompt (required by the framework)                <- edit this
tools/custom_tools.py      3 custom tools: search_files, write_note, word_count
workspace/                 the files Atlas may read and search (tools are sandboxed to this folder)
run.py                     3 lines of glue: starts the framework's CLI with this agent's config
demo.py                    scripted walkthrough that exercises every tool, then prints what happened
tests/                     tests for the tools, the approval gate, the CLI wiring and the demo
data/                      created at runtime: memory, sessions, plan status, audit trace   (git-ignored)
metrics/                   exported after every run: metrics.json + metrics.prom             (git-ignored)
```
Paths in the config are relative to the folder that contains `agents/` (here `test/sample-agent`).

## The 14 tools

| tool | what it does | comes from |
|---|---|---|
| `current_time`, `calculator`, `list_files`, `read_file` | built-ins (files are sandboxed to `workspace/`) | framework, `[tools] enabled` |
| `search_files` | case-insensitive search across the workspace's text files, returns `file:line` matches | `tools/custom_tools.py` |
| `write_note` | saves a markdown note to `workspace/notes/`, never overwrites; **asks you first** | `tools/custom_tools.py` |
| `word_count` | words and characters of a text | `tools/custom_tools.py` |
| `think` | private scratchpad, shown as `[think]` lines (`/think off` hides them) | framework |
| `plan_create`, `plan_update`, `plan_add` | the checklist and progress bar | framework |
| `remember`, `recall`, `forget` | long-term memory in `data/memory.json`; relevant items are injected into every prompt | framework |

## Use a real LLM

By default the config uses the offline `mock` model, which only understands a few keywords (`calc 6*7`, `plan: a; b; c`,
`remember ...`, `recall ...`, `think ...`, `what time is it`). To let a real model use all the tools by itself, set the
`[llm]` section in `agents/configfile.config`, or override it per run:

```bash
export OPENAI_API_KEY=sk-...        # the config stores only the NAME of the variable, never the key
AGENTFW_LLM_PROVIDER=openai_compatible AGENTFW_LLM_MODEL=gpt-4o-mini \
AGENTFW_LLM_BASE_URL=https://api.openai.com/v1 AGENTFW_LLM_API_KEY_ENV=OPENAI_API_KEY \
python test/sample-agent/run.py
```
Local models work too (Ollama: `base_url = http://localhost:11434/v1`, leave `api_key_env` empty). Anthropic:
`provider = anthropic`, `base_url = https://api.anthropic.com/v1`. Then try:
*"Find every file that mentions the deadline, work out the total budget from project-notes.txt, and save a short status
note."* - you will see the plan appear, tools run, and a y/n prompt before `write_note` saves anything.

## Things worth knowing

* **Approval:** `[safety] require_approval = write_note`. Add other tool names (e.g. `read_file`) to be asked before
  they run. Without an approver (library use) such tools are denied.
* **Plan and progress:** `/plan` shows the checklist and bar; `data/plan_status.json` is the same thing as JSON for a UI.
* **Memory:** survives restarts. `/memory`, `/remember <text>`, `/forget <id>` manage it by hand. Secrets are redacted.
* **Sessions:** `--session work` saves the conversation and resumes it next time (`data/sessions/work.json`).
* **Metrics:** `/metrics` prints a summary; `metrics/metrics.json` and `metrics/metrics.prom` are rewritten after every run.
* **Monitor:** `--monitor` serves a live dashboard plus `/health`, `/status` and `/metrics` on `127.0.0.1:8765`.
* **Audit trail:** `data/trace.jsonl` records every event (secrets redacted).
* **Limits:** `[agent] max_steps`, `[safety] tool_timeout`, `loop_limit` and per-run token/cost/time caps keep a runaway
  model in check.

## Add your own tool

In `tools/custom_tools.py` (the function can also take just `registry` if it doesn't need the workspace):

```python
def register(registry, workspace):          # workspace = the sandbox folder from [tools] workspace
    @registry.register("shout", "Upper-case a text.", {"text": "what to shout"})
    def shout(text: str):
        return str(text).upper()            # return a string; raise an exception to report an error to the model
```
then add `shout` to `[tools] enabled`. Done - the model sees it in its tool list automatically.

## Use it from your own code

```python
import sys; sys.path.insert(0, "agent-framework")
from agent import Agent
from config import load_config

cfg = load_config("test/sample-agent/agents/configfile.config")
agent = Agent.from_files(cfg, approver=lambda tool, args: True)   # approver decides for write_note
agent.on(lambda event: print(event["type"]))                      # stream events to your own UI
print(agent.run("Search the files for the deadline."))
print(agent.progress_bar(), agent.metrics_snapshot()["llm"]["calls"])
```
`demo.py` is a complete, commented example of exactly this.
