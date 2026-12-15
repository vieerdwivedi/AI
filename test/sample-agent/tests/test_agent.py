import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent  # test/sample-agent
sys.path.insert(0, str(HERE))
import demo  # noqa: E402  (also puts /agent-framework on sys.path)

import cli  # noqa: E402  framework CLI
from agent import Agent  # noqa: E402
from config import load_config  # noqa: E402
from llm import LLMProvider, LLMResponse  # noqa: E402
from tools import build_registry  # noqa: E402


class Scripted(LLMProvider):
    def __init__(self, replies):
        self.replies = list(replies)

    def chat(self, messages):
        return LLMResponse(self.replies.pop(0) if self.replies else "done", 10, 5)


class Base(unittest.TestCase):
    """Every test works on a throw-away copy of the agent project."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name) / "project"
        for name in ("agents", "tools"):
            shutil.copytree(HERE / name, self.tmp / name)
        shutil.copytree(HERE / "workspace", self.tmp / "workspace", ignore=shutil.ignore_patterns("notes"))
        self.config_path = self.tmp / "agents" / "configfile.config"
        self.cfg = load_config(self.config_path)
        self.ws = self.tmp / "workspace"

    def registry(self):
        return build_registry(self.cfg.tools, self.cfg.root)


class CustomToolTests(Base):
    def test_search_files(self):
        r = self.registry()
        out = r.call("search_files", {"query": "DEADLINE"})  # case-insensitive
        for name in ("project-notes.txt:", "meeting-2026-12-01.md:", "todo.md:"):
            self.assertIn(name, out)
        self.assertEqual(r.call("search_files", {"query": "zzz-nothing"}), "no matches")
        self.assertIn("ERROR", r.call("search_files", {"query": "  "}))

    def test_search_skips_non_text_files_and_symlinks_that_escape(self):
        (self.ws / "code.py").write_text("deadline in python\n")
        (self.ws / "pic.png").write_bytes(b"deadline\x00\x01")
        outside = self.tmp.parent / "outside.txt"
        outside.write_text("deadline SECRET outside the workspace\n")
        try:
            os.symlink(outside, self.ws / "link.txt")
        except OSError:
            self.skipTest("symlinks not available")
        r = self.registry()
        out = r.call("search_files", {"query": "deadline"})
        for bad in ("code.py", "pic.png", "link.txt", "SECRET"):
            self.assertNotIn(bad, out)
        self.assertIn("workspace", r.call("read_file", {"path": "link.txt"}))  # built-in sandbox agrees
        self.assertNotIn("SECRET", r.call("read_file", {"path": "link.txt"}))

    def test_search_results_are_capped(self):
        (self.ws / "big.txt").write_text("\n".join(f"deadline number {i}" for i in range(50)))
        out = self.registry().call("search_files", {"query": "deadline"})
        self.assertEqual(len(out.splitlines()), 21)
        self.assertTrue(out.endswith("showing the first 20 matches only)"))

    def test_write_note_creates_unique_files_and_never_overwrites(self):
        r = self.registry()
        self.assertEqual(r.call("write_note", {"title": "My Note", "text": "hello"}), "saved notes/my-note.md")
        self.assertEqual((self.ws / "notes" / "my-note.md").read_text(), "# My Note\n\nhello\n")
        self.assertEqual(r.call("write_note", {"title": "My Note", "text": "second"}), "saved notes/my-note-2.md")
        self.assertIn("hello", (self.ws / "notes" / "my-note.md").read_text())  # first one untouched
        self.assertEqual(r.call("write_note", {"title": "!!!", "text": "x"}), "saved notes/note.md")

    def test_write_note_cannot_escape_the_workspace(self):
        r = self.registry()
        self.assertEqual(r.call("write_note", {"title": "../../etc/passwd", "text": "x"}), "saved notes/etc-passwd.md")
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["agents", "tools", "workspace"])
        elsewhere = self.tmp.parent / "elsewhere"
        elsewhere.mkdir()
        shutil.rmtree(self.ws / "notes")
        try:
            os.symlink(elsewhere, self.ws / "notes")
        except OSError:
            self.skipTest("symlinks not available")
        out = r.call("write_note", {"title": "x", "text": "y"})
        self.assertIn("outside the workspace", out)
        self.assertEqual(list(elsewhere.iterdir()), [])

    def test_write_note_validation(self):
        r = self.registry()
        for args in ({"title": "", "text": "x"}, {"title": "t", "text": "   "}, {"title": "t", "text": "x" * 20_001}):
            self.assertIn("ERROR", r.call("write_note", args))
        self.assertFalse((self.ws / "notes").exists() and list((self.ws / "notes").iterdir()))

    def test_word_count(self):
        self.assertEqual(self.registry().call("word_count", {"text": "one two  three"}), "3 words, 14 characters")


class AgentTests(Base):
    def make(self, replies, approver=None):
        a = Agent(self.cfg, "You are a test agent.", provider=Scripted(replies), approver=approver)
        a.events = []
        a.on(a.events.append)
        return a

    def test_all_fourteen_tools_are_available(self):
        a = self.make([])
        self.assertEqual(len(a.tools.names), 14)
        for name in ("search_files", "write_note", "word_count", "think", "plan_create", "remember", "calculator"):
            self.assertIn(name, a.tools.names)

    def test_write_note_needs_approval(self):
        call = demo.call("write_note", title="Hello", text="body")
        denied = self.make([call, "ok"])  # no approver at all -> denied
        denied.run("save it")
        self.assertFalse((self.ws / "notes").exists())
        self.assertTrue(any(e["type"] == "approval" and not e["approved"] for e in denied.events))
        said_no = self.make([call, "ok"], approver=lambda n, a: False)
        said_no.run("save it")
        self.assertFalse((self.ws / "notes").exists())
        said_yes = self.make([call, "ok"], approver=lambda n, a: True)
        said_yes.run("save it")
        self.assertTrue((self.ws / "notes" / "hello.md").is_file())

    def test_framework_cli_runs_this_agent(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["--config", str(self.config_path), "--once", "calc 6*7", "--quiet"])
        self.assertEqual(code, 0)
        self.assertIn("42", out.getvalue())
        self.assertTrue((self.tmp / "metrics" / "metrics.json").is_file())  # metrics land in <agent>/metrics
        self.assertTrue((self.tmp / "metrics" / "metrics.prom").is_file())

    def test_run_py_entry_point(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, str(HERE / "run.py"), "--config", str(self.config_path),
                            "--once", "calc 2+2", "--quiet"], capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("4", r.stdout)
        h = subprocess.run([sys.executable, str(HERE / "run.py"), "--help"], capture_output=True, text=True,
                           timeout=60, env=env)
        self.assertEqual(h.returncode, 0)
        self.assertIn("--monitor", h.stdout)


class EntryPointTests(Base):
    def test_clear_error_when_the_framework_cannot_be_found(self):
        elsewhere = self.tmp.parent / "a" / "b"
        elsewhere.mkdir(parents=True)
        shutil.copy(HERE / "run.py", elsewhere / "run.py")
        env = {k: v for k, v in os.environ.items() if k != "AGENTFW_HOME"}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        r = subprocess.run([sys.executable, str(elsewhere / "run.py"), "--once", "hi"], capture_output=True,
                           text=True, timeout=60, env=env)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("AGENTFW_HOME", r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        # ...and pointing AGENTFW_HOME at the framework makes the same copy work
        env["AGENTFW_HOME"] = str(HERE.parents[1] / "agent-framework")
        ok = subprocess.run([sys.executable, str(elsewhere / "run.py"), "--config", str(self.config_path),
                             "--once", "calc 2+2", "--quiet"], capture_output=True, text=True, timeout=60, env=env)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn("4", ok.stdout)


class DemoTests(Base):
    def test_demo_uses_every_tool_and_stays_isolated(self):
        result = demo.run_demo(self.cfg, echo=lambda *_: None)
        self.assertTrue(result["ok"])
        self.assertTrue(result["all_tools_used"])
        self.assertEqual(len(result["tools_used"]), 14)
        self.assertEqual(result["plan_percent"], 100)
        self.assertIn("1460", result["note"])
        self.assertEqual(result["memory"], ["Atlas release deadline is Friday 11 December"])
        for rel in result["files"]:
            self.assertTrue((self.tmp / rel).is_file(), rel)  # everything was written inside the temp project
        self.assertIn("data/demo/metrics/metrics.prom", result["files"])
        self.assertFalse((self.ws / "notes").exists())  # the demo worked on a copy of the workspace

    def test_demo_is_repeatable(self):
        first = demo.run_demo(self.cfg, echo=lambda *_: None)
        cfg2 = load_config(self.config_path)
        second = demo.run_demo(cfg2, echo=lambda *_: None)
        self.assertEqual(first["note"], second["note"])  # a fresh copy each time, so the note is not "-2"
        self.assertEqual(second["memory"], first["memory"])


if __name__ == "__main__":
    unittest.main()
