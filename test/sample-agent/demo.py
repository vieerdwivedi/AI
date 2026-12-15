"""Offline tour of the Atlas agent: one run that uses EVERY tool.

    python test/sample-agent/demo.py          # approvals are granted automatically
    python test/sample-agent/demo.py --ask    # you answer y/n when the agent wants to save a note

A real LLM decides which tools to call; here a scripted stand-in (DemoLLM) replays a fixed list of replies so the
tour works offline and is repeatable. Everything around it is the real framework: the agent loop, planner,
long-term memory, safety checks (approval, timeouts, loop guard), metrics export and the event stream.

The demo is isolated: it works on a COPY of workspace/ and writes everything to data/demo/ (git-ignored), so it
never touches your real workspace, memory or metrics. Open data/demo/ afterwards to see the raw files.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAMEWORK = Path(os.environ.get("AGENTFW_HOME") or HERE.parents[1] / "agent-framework")
if not (FRAMEWORK / "cli.py").is_file():
    sys.exit(f"Cannot find the agent framework at {FRAMEWORK}.\n"
             "Set the AGENTFW_HOME environment variable to the agent-framework folder (the one containing cli.py).")
sys.path.insert(0, str(FRAMEWORK))

from agent import Agent                      # noqa: E402  the agent loop
from config import ConfigError, load_config  # noqa: E402  reads agents/configfile.config
from llm import LLMProvider, LLMResponse     # noqa: E402  base class for model backends
from metrics import format_metrics           # noqa: E402

CONFIG = HERE / "agents" / "configfile.config"
TASK = "Write a short project status note and save it."
NOTE_TEXT = ("Project Atlas is on track. Budget: 1460 USD (1200 base + 15% contingency + 80 licences). "
             "Deadline: Friday 11 December. Risk: vendor delay on the data export.")


def call(name: str, **args) -> str:
    """A model calls a tool by replying with JSON: {"tool": "<name>", "args": {...}}"""
    return json.dumps({"tool": name, "args": args})


SCRIPT = [
    call("think", thought="Multi-step job: plan, gather facts, do the maths, write the note, remember the deadline."),
    call("plan_create", goal="Write a project status note", steps=[
        "Find out today's date and what files exist", "Search the files for the deadline",
        "Read the budget notes", "Work out the total budget", "Write and save the status note",
        "Remember the deadline"]),
    call("plan_update", id=1, status="in_progress"),
    call("current_time"),
    call("list_files", path="."),
    call("plan_update", id=1, status="done"),
    call("plan_update", id=2, status="in_progress"),
    call("search_files", query="deadline"),                    # custom tool
    call("plan_update", id=2, status="done", note="3 files mention it"),
    call("plan_update", id=3, status="in_progress"),
    call("read_file", path="project-notes.txt"),
    call("plan_update", id=3, status="done"),
    call("plan_update", id=4, status="in_progress"),
    call("calculator", expression="1200 + 1200*0.15 + 80"),
    call("plan_add", title="Double-check the total", after=4),  # the plan grows mid-flight (new step gets id 7)
    call("calculator", expression="round(1200*1.15 + 80)"),
    call("plan_update", id=7, status="done"),
    call("plan_update", id=4, status="done", note="1460 USD"),
    call("plan_update", id=5, status="in_progress"),
    call("word_count", text=NOTE_TEXT),                         # custom tool
    call("write_note", title="Atlas status", text=NOTE_TEXT),   # custom tool, needs approval ([safety] require_approval)
    call("plan_update", id=5, status="done"),
    call("plan_update", id=6, status="in_progress"),
    call("remember", text="Atlas release deadline is Friday 11 December", tags="deadline"),
    call("remember", text="Status notes are saved in workspace/notes", tags="howto"),
    call("recall", query="deadline"),
    call("forget", id=2),
    call("plan_update", id=6, status="done"),
    # a reply WITHOUT a tool call is the final answer; <think> blocks are stripped and shown as thinking
    "<think>All steps are done.</think>I saved the status note to workspace/notes/atlas-status.md: "
    "Atlas is on track, total budget 1460 USD, deadline Friday 11 December.",
]


class DemoLLM(LLMProvider):
    """Replays SCRIPT. (Real providers live in agent-framework/llm.py.)"""

    def __init__(self, script, delay: float = 0.0):
        self.script = list(script)
        self.delay = delay

    def chat(self, messages):
        time.sleep(self.delay)
        return LLMResponse(self.script.pop(0) if self.script else "(script finished)")


class Reporter:
    """agent.on(callback): the event stream is how a UI follows the agent."""

    def __init__(self, agent: Agent, echo):
        self.agent, self.echo = agent, echo

    def line(self, tag: str, text: str) -> None:
        self.echo(f"  {tag:<8}| {text}")

    def __call__(self, ev: dict) -> None:
        t = ev["type"]
        if t == "run_start":
            self.line("run", f"start: {ev['input'][:80]}")
        elif t == "think":
            self.line("think", ev["text"][:110])
        elif t == "tool_call":
            self.line("tool", f"{ev['name']}({json.dumps(ev['args'])[:100]})")
        elif t == "tool_result":
            self.line("result", ("OK  " if ev["ok"] else "ERR ") + ev["result"].replace("\n", " | ")[:100])
        elif t == "plan":
            p = self.agent.progress()
            self.line("plan", f"{self.agent.progress_bar(16, ascii=True)}  next: {p['current'] or 'all done'}")
        elif t == "memory":
            what = f"{ev['count']} injected" if ev["action"] == "inject" else (ev.get("text") or f"#{ev.get('id')}")
            self.line("memory", f"{ev['action']}: {what}")
        elif t == "approval":
            self.line("approve", f"{ev['name']}: {'approved' if ev['approved'] else 'DENIED'}")
        elif t in ("repair", "loop", "limit"):
            self.line("guard", f"{t}: {ev.get('reason') or ev.get('name') or ''}")
        elif t == "run_end":
            self.line("run", f"end ok={ev['ok']} steps={ev['steps']} {ev['seconds']}s")


def make_approver(ask: bool):
    """Called for tools listed in [safety] require_approval. Return True to allow the call."""
    def approve(name: str, args: dict) -> bool:
        if not ask:
            return True
        try:
            return input(f"  allow {name}({json.dumps(args)[:120]})? [y/N] ").strip().lower() in ("y", "yes")
        except EOFError:
            return False
    return approve


def run_demo(cfg, ask: bool = False, echo=print, delay: float = 0.0) -> dict:
    """Run the scripted tour with everything redirected into <root>/data/demo. Returns what happened."""
    demo = cfg.resolve("data/demo")
    shutil.rmtree(demo, ignore_errors=True)
    shutil.copytree(cfg.resolve(cfg.tools.workspace), demo / "workspace")  # work on a copy
    cfg.tools.workspace = "data/demo/workspace"
    cfg.memory.memory_file = "data/demo/memory.json"
    cfg.memory.session_dir = "data/demo/sessions"
    cfg.planning.status_file = "data/demo/plan_status.json"
    cfg.metrics.export_path = "data/demo/metrics/metrics.json"
    cfg.logging.trace_file = "data/demo/trace.jsonl"
    cfg.agent.max_steps = len(SCRIPT) + 1  # the tour needs more steps than a normal run ([agent] max_steps is for real use)

    agent = Agent.from_files(cfg, provider=DemoLLM(SCRIPT, delay), approver=make_approver(ask))  # <- create
    agent.on(Reporter(agent, echo))                                                              # <- subscribe
    answer = agent.run(TASK)                                                                     # <- run

    snap = agent.metrics_snapshot()
    used, available = set(snap["tools"]["by_name"]), set(agent.tools.names)
    note = demo / "workspace" / "notes" / "atlas-status.md"
    return {
        "answer": answer, "ok": snap["runs"]["failures"] == 0,
        "tools_used": sorted(used & available), "tools_available": sorted(available),
        "all_tools_used": used >= available,
        "plan_percent": (agent.progress() or {}).get("percent"),
        "bar": agent.progress_bar(24, ascii=True), "checklist": agent.checklist(),
        "note": note.read_text(encoding="utf-8") if note.is_file() else "",
        "memory": [i.text for i in agent.memory.all()] if agent.memory else [],
        "metrics": format_metrics(snap),
        "files": sorted(str(p.relative_to(cfg.root)) for p in demo.rglob("*")
                        if p.is_file() and "workspace" not in p.parts),
    }


def summarize(r: dict, echo=print) -> None:
    echo("\nFinal answer:\n  " + r["answer"])
    echo("\nProgress : " + r["bar"])
    echo("Checklist:\n  " + r["checklist"].replace("\n", "\n  "))
    echo(f"\nTools used: {len(r['tools_used'])}/{len(r['tools_available'])}  ({', '.join(r['tools_used'])})")
    echo("\nThe note the agent saved (data/demo/workspace/notes/atlas-status.md):\n  " + r["note"].replace("\n", "\n  "))
    echo("Long-term memory afterwards: " + "; ".join(r["memory"]))
    echo("\nMetrics:\n  " + r["metrics"].replace("\n", "\n  "))
    echo("\nFiles written (open them to see the raw data):\n  " + "\n  ".join(r["files"]))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Offline tour of the Atlas agent (uses every tool).")
    ap.add_argument("--ask", action="store_true", help="ask y/n before write_note runs")
    args = ap.parse_args(argv)
    try:
        cfg = load_config(CONFIG)
    except ConfigError as e:
        print(f"Config error: {e}", file=sys.stderr)
        return 2
    print(f"Atlas demo - scripted LLM, real framework ({len(SCRIPT)} model replies)\n")
    result = run_demo(cfg, ask=args.ask)
    summarize(result)
    return 0 if result["ok"] and result["all_tools_used"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
