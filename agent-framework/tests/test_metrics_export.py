import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

FRAMEWORK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FRAMEWORK))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cli
from config import Config, ConfigError, MetricsConfig, load_config
from metrics import Metrics, export_snapshots, parse_formats
from test_framework import Base, tool  # noqa: E402


class MetricsExportTests(Base):
    def snap(self):
        m = Metrics()
        m.record_llm("chat", 0.1, 10, 5)
        return m.snapshot(memory_items=1)

    def test_parse_formats(self):
        self.assertEqual(parse_formats("json, prometheus"), ["json", "prometheus"])
        self.assertEqual(parse_formats(" JSON ,json, Prometheus ,"), ["json", "prometheus"])  # case, dupes, blanks
        for bad in ("", " , ", "json, xml", "csv"):
            with self.assertRaises(ValueError):
                parse_formats(bad)

    def test_single_format_writes_exactly_the_given_path(self):
        (p,) = export_snapshots(self.snap(), self.tmp / "out.dat", "prometheus")
        self.assertEqual(p, self.tmp / "out.dat")
        self.assertIn("agentfw_llm_calls_total 1", p.read_text())

    def test_several_formats_swap_the_extension(self):
        paths = export_snapshots(self.snap(), self.tmp / "metrics" / "metrics.json", "json, prometheus, jsonl")
        self.assertEqual([p.name for p in paths], ["metrics.json", "metrics.prom", "metrics.jsonl"])
        self.assertEqual(json.loads(paths[0].read_text())["llm"]["calls"], 1)
        self.assertIn("# TYPE agentfw_llm_calls_total counter", paths[1].read_text())
        self.assertEqual(json.loads(paths[2].read_text().strip())["llm"]["calls"], 1)
        # works when export_path has no extension, too
        self.assertEqual([p.name for p in export_snapshots(self.snap(), self.tmp / "m" / "stats", "json, prometheus")],
                         ["stats.json", "stats.prom"])

    def test_defaults_target_the_project_level_metrics_folder(self):
        m = MetricsConfig()
        self.assertEqual((m.export_path, m.format), ("metrics/metrics.json", "json, prometheus"))
        self.assertEqual(Config(root=self.tmp).resolve(m.export_path), self.tmp / "metrics" / "metrics.json")

    def test_agent_run_exports_every_configured_format(self):
        cfg = self.cfg(metrics={"export_path": str(self.tmp / "metrics" / "metrics.json"),
                                "format": "json, prometheus, jsonl"})
        a = self.agent([tool("calculator", expression="1+1"), "two", "again"], cfg=cfg)
        a.run("add")
        folder = self.tmp / "metrics"
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ["metrics.json", "metrics.jsonl", "metrics.prom"])
        self.assertEqual(json.loads((folder / "metrics.json").read_text())["llm"]["calls"], 2)
        self.assertIn("agentfw_tool_calls_total{tool=\"calculator\"} 1", (folder / "metrics.prom").read_text())
        a.run("once more")  # json/prom are overwritten, jsonl gets a second line
        self.assertEqual(json.loads((folder / "metrics.json").read_text())["runs"]["count"], 2)
        self.assertEqual(len((folder / "metrics.jsonl").read_text().strip().splitlines()), 2)

    def test_export_metrics_returns_paths_and_accepts_overrides(self):
        a = self.agent(["hi"])
        a.run("x")
        paths = a.export_metrics(str(self.tmp / "extra" / "snap.json"), "json")
        self.assertEqual(paths, [self.tmp / "extra" / "snap.json"])
        self.assertTrue(paths[0].is_file())

    def test_export_can_be_switched_off(self):
        a = self.agent(["hi"], cfg=self.cfg(metrics={"export_every_run": False}))
        a.run("x")
        self.assertFalse((self.tmp / "metrics.json").exists())

    def test_invalid_format_in_config_file(self):
        d = self.tmp / "agents"
        d.mkdir()
        p = d / "configfile.config"
        for bad in ("json, xml", " , "):
            p.write_text(f"[metrics]\nformat = {bad}\n")
            with self.assertRaises(ConfigError):
                load_config(p)
        p.write_text("[metrics]\nformat = json, jsonl\n")
        self.assertEqual(load_config(p).metrics.format, "json, jsonl")


class MetricsExportCLITests(Base):
    def project(self, extra=""):
        (self.tmp / "agents").mkdir()
        (self.tmp / "agents" / "prompt.md").write_text("You are a CLI test agent.")
        p = self.tmp / "agents" / "configfile.config"
        p.write_text("[logging]\ntrace_file =\n[metrics]\nexport_path = metrics/metrics.json\n" + extra)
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

    def test_runs_land_in_the_metrics_folder_next_to_agents(self):
        cfgp = self.project()
        code, _, _ = self.run_cli("--config", str(cfgp), "--once", "hello")
        self.assertEqual(code, 0)
        self.assertEqual(sorted(p.name for p in (self.tmp / "metrics").iterdir()), ["metrics.json", "metrics.prom"])

    def test_export_command_lists_every_file(self):
        cfgp = self.project("export_every_run = false\nformat = json, prometheus, jsonl\n")
        _, out, _ = self.run_cli("--config", str(cfgp), stdin="hello\n/export\n/quit\n")
        line = [l for l in out.splitlines() if "metrics written to" in l][0]  # prompt text may prefix the line
        for name in ("metrics.json", "metrics.prom", "metrics.jsonl"):
            self.assertIn(name, line)
        self.assertEqual(len(list((self.tmp / "metrics").iterdir())), 3)

    def test_metrics_out_with_several_formats(self):
        cfgp = self.project()
        target = self.tmp / "custom" / "run.json"
        code, _, _ = self.run_cli("--config", str(cfgp), "--once", "hi", "--metrics-out", str(target),
                                  "--metrics-format", "json,prometheus")
        self.assertEqual(code, 0)
        self.assertTrue((self.tmp / "custom" / "run.json").is_file())
        self.assertTrue((self.tmp / "custom" / "run.prom").is_file())

    def test_bad_metrics_format_is_a_clean_error(self):
        cfgp = self.project()
        code, _, err = self.run_cli("--config", str(cfgp), "--once", "hi", "--metrics-format", "json,xml")
        self.assertEqual(code, 2)
        self.assertIn("Config error", err)
        self.assertIn("xml", err)


if __name__ == "__main__":
    unittest.main()
