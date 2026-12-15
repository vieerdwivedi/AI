import contextlib
import io
import sys
import unittest
from pathlib import Path

FRAMEWORK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FRAMEWORK))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cli
from config import Config, load_config
from test_framework import Base  # noqa: E402


class StandaloneProjectTests(Base):
    """A brand-new project needs only a prompt and a 2-line config, and must not scatter files around."""

    def project(self, config_text="[llm]\nprovider = mock\n"):
        (self.tmp / "agents").mkdir()
        (self.tmp / "agents" / "prompt.md").write_text("You are a helpful assistant.")
        p = self.tmp / "agents" / "configfile.config"
        p.write_text(config_text)
        return p

    def run_cli(self, *argv, stdin=""):
        out, err = io.StringIO(), io.StringIO()
        old = sys.stdin
        sys.stdin = io.StringIO(stdin)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = cli.main(list(argv))
        finally:
            sys.stdin = old
        return code, out.getvalue(), err.getvalue()

    def test_defaults_are_project_relative_and_tidy(self):
        c = Config(root=self.tmp)
        for value in (c.memory.memory_file, c.memory.session_dir, c.planning.status_file, c.logging.trace_file):
            self.assertTrue(value.startswith("data/"), value)
        self.assertEqual((c.metrics.export_path, c.tools.workspace), ("metrics/metrics.json", "workspace"))
        self.assertNotIn("agent-framework", repr(c))

    def test_two_line_config_works_end_to_end(self):
        cfgp = self.project()
        cfg = load_config(cfgp)
        self.assertEqual((cfg.llm.provider, cfg.root), ("mock", self.tmp))
        code, out, _ = self.run_cli("--config", str(cfgp), "--quiet", "--once", "calc 6*7")
        self.assertEqual(code, 0)
        self.assertIn("42", out)

    def test_runtime_files_stay_inside_data_and_metrics(self):
        cfgp = self.project()
        self.run_cli("--config", str(cfgp), "--quiet", "--session", "s",
                     stdin="remember my cat is called Miso\nplan: a; b\n/quit\n")
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["agents", "data", "metrics"])
        self.assertEqual(sorted(p.name for p in (self.tmp / "data").iterdir()),
                         ["memory.json", "plan_status.json", "sessions", "trace.jsonl"])
        self.assertEqual(sorted(p.name for p in (self.tmp / "metrics").iterdir()), ["metrics.json", "metrics.prom"])

    def test_read_file_sandbox_defaults_to_workspace_folder(self):
        cfgp = self.project("[llm]\nprovider = mock\n[tools]\nenabled = list_files, read_file\n")
        ws = self.tmp / "workspace"
        ws.mkdir()
        (ws / "hello.txt").write_text("hi there")
        (self.tmp / "secret.txt").write_text("outside")
        from agent import Agent, load_prompt
        a = Agent.from_files(load_config(cfgp))
        self.assertIn("hello.txt", a.tools.call("list_files", {"path": "."}))
        self.assertEqual(a.tools.call("read_file", {"path": "hello.txt"}), "hi there")
        self.assertIn("workspace", a.tools.call("read_file", {"path": "../secret.txt"}))  # cannot leave the sandbox


if __name__ == "__main__":
    unittest.main()
