"""Shared config for all agents (agents/config.env + [section:agent] overrides + agents/<name>/ folders) and the MCP bridge."""
import importlib.util
import json
import os
import socket
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

FRAMEWORK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FRAMEWORK))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import config as cfgmod  # noqa: E402
import mcp_bridge  # noqa: E402
from agent import Agent  # noqa: E402
from cli import main as cli_main  # noqa: E402
from config import Config, ConfigError, load_config  # noqa: E402
from test_framework import Base, Scripted, tool  # noqa: E402
from tools import ToolRegistry, build_registry  # noqa: E402

REPO = FRAMEWORK.parent

BASE_CONFIG = """
[llm]
provider = mock
model = mock-1
[agent]
name = assistant
prompt_file = agents/prompt.md
max_steps = 8
[memory]
memory_file = data/memory/long_term.json
session_dir = data/sessions
[planning]
status_file = data/state/plan_status.json
[logging]
trace_file = data/logs/trace.jsonl
[metrics]
export_path = metrics/metrics.json
[tools]
enabled = current_time
workspace = workspace
"""


# ---------------------------------------------------------------------------------------------- a tiny MCP server (streamable HTTP)
TOOLS = [
    {"name": "echo", "description": "Echo the arguments back. Extra detail that should not reach the short description.",
     "inputSchema": {"type": "object", "required": ["text"], "properties": {
         "text": {"type": "string", "description": "Text to echo."},
         "data": {"anyOf": [{"type": "object"}, {"type": "null"}], "default": None},
         "times": {"type": "integer", "default": 1}}}},
    {"name": "add", "description": "Add two integers.",
     "inputSchema": {"type": "object", "required": ["a", "b"], "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}}}},
    {"name": "fail", "description": "Always fails with a tool error.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "big", "description": "Return a very long text.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "bigjson", "description": "Return a large JSON object.", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "current_time", "description": "Clashes with the built-in tool name.", "inputSchema": {"type": "object", "properties": {}}},
]


class FakeMCP:
    def __init__(self):
        outer = self
        self.calls = []
        self.initializations = 0

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, obj, sse=False, status=200, sid=None):
                body = json.dumps(obj)
                if sse:
                    body = "event: message\ndata: " + body + "\n\n"
                data = body.encode()
                self.send_response(status)
                self.send_header("Content-Type", "text/event-stream" if sse else "application/json")
                self.send_header("Content-Length", str(len(data)))
                if sid:
                    self.send_header("Mcp-Session-Id", sid)
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self):
                msg = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                method, rid = msg.get("method"), msg.get("id")
                if method == "initialize":
                    outer.initializations += 1
                    return self._send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2025-03-26", "capabilities": {}, "serverInfo": {"name": "fake"}}},
                                      sid="sess-%d" % outer.initializations)
                if rid is None:  # notification
                    self.send_response(202)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                params = msg.get("params") or {}
                if method == "tools/list":
                    if not params.get("cursor"):
                        return self._send({"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS[:2], "nextCursor": "p2"}})
                    return self._send({"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS[2:]}}, sse=True)
                if method == "tools/call":
                    name, args = params["name"], params.get("arguments", {})
                    outer.calls.append((name, args))
                    if name == "fail":
                        res = {"content": [{"type": "text", "text": "boom: tool failed"}], "isError": True}
                    elif name == "big":
                        res = {"content": [{"type": "text", "text": "x" * 10000}]}
                    elif name == "bigjson":
                        doc = {"intro": "i" * 3000, "items": [{"n": i, "t": "t" * 100} for i in range(200)], "tail": {"keep": "me", "deep": ["z" * 500] * 40}}
                        res = {"content": [{"type": "text", "text": json.dumps(doc, indent=2)}]}
                    elif name == "add":
                        res = {"content": [{"type": "text", "text": str(args["a"] + args["b"])}]}
                    else:
                        res = {"content": [{"type": "text", "text": json.dumps(args, sort_keys=True)}]}
                    return self._send({"jsonrpc": "2.0", "id": rid, "result": res}, sse=(name == "add"))
                return self._send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "no such method"}})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d/mcp" % self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# ---------------------------------------------------------------------------------------------- config
class SharedConfigTests(Base):
    def project(self, extra="", agents=("foo",), tools_py=False):
        (self.tmp / "agents").mkdir(exist_ok=True)
        (self.tmp / "agents" / "config.env").write_text(BASE_CONFIG + extra)
        for a in agents:
            (self.tmp / "agents" / a).mkdir(exist_ok=True)
            (self.tmp / "agents" / a / "prompt.md").write_text("You are %s." % a)
        if tools_py:
            (self.tmp / "agents" / "foo" / "tools.py").write_text("def register(registry):\n    pass\n")
        return self.tmp / "agents" / "config.env"

    def test_default_config_is_the_shared_config_env(self):
        self.assertEqual(cfgmod.DEFAULT_CONFIG, REPO / "agents" / "config.env")
        self.assertTrue(cfgmod.DEFAULT_CONFIG.is_file())

    def test_shipped_config_loads_plain_and_for_the_lalkitab_agent(self):
        plain = load_config()
        self.assertEqual(plain.agent_id, "")
        lk = load_config(agent="lalkitab")
        self.assertEqual((lk.agent_id, lk.agent.name, lk.agent.prompt_file), ("lalkitab", "lalkitab", "agents/lalkitab/prompt.md"))
        self.assertEqual(lk.agent.mcp_server_list, ["lalkitab"])
        self.assertTrue(lk.mcp_servers["lalkitab"].startswith("http://127.0.0.1:8080"))
        self.assertTrue((REPO / lk.agent.prompt_file).is_file())

    def test_legacy_configfile_used_only_when_config_env_is_missing(self):
        d = self.tmp / "agents"
        d.mkdir()
        (d / "configfile.config").write_text("[llm]\nprovider = mock\nmodel = legacy\n")
        with mock.patch.object(cfgmod, "DEFAULT_CONFIG", d / "config.env"), mock.patch.object(cfgmod, "_LEGACY_CONFIG", d / "configfile.config"):
            self.assertEqual(load_config().llm.model, "legacy")
            (d / "config.env").write_text("[llm]\nprovider = mock\nmodel = shared\n")
            self.assertEqual(load_config().llm.model, "shared")

    def test_missing_config_is_a_clean_error(self):
        with self.assertRaises(ConfigError):
            load_config(self.tmp / "agents" / "nope.env")

    def test_agent_override_section_beats_shared_section(self):
        p = self.project("[agent:foo]\nmax_steps = 20\n[llm:foo]\ntemperature = 0.9\n")
        foo = load_config(p, agent="foo")
        self.assertEqual((foo.agent.max_steps, foo.llm.temperature), (20, 0.9))
        plain = load_config(p)
        self.assertEqual((plain.agent.max_steps, plain.llm.temperature), (8, 0.2))

    def test_override_for_another_agent_is_ignored(self):
        p = self.project("[agent:bar]\nmax_steps = 99\n", agents=("foo", "bar"))
        self.assertEqual(load_config(p, agent="foo").agent.max_steps, 8)
        self.assertEqual(load_config(p, agent="bar").agent.max_steps, 99)

    def test_folder_convention_name_prompt_and_tools(self):
        p = self.project(tools_py=True)
        c = load_config(p, agent="foo")
        self.assertEqual((c.agent.name, c.agent.prompt_file, c.tools.custom_module), ("foo", "agents/foo/prompt.md", "agents/foo/tools.py"))
        self.assertEqual(load_config(p, agent="foo").root, self.tmp)

    def test_no_tools_py_means_no_custom_module(self):
        self.assertEqual(load_config(self.project(), agent="foo").tools.custom_module, "")

    def test_explicit_agent_override_wins_over_the_convention(self):
        p = self.project("[agent:foo]\nname = Fu\nprompt_file = agents/other.md\n")
        c = load_config(p, agent="foo")
        self.assertEqual((c.agent.name, c.agent.prompt_file), ("Fu", "agents/other.md"))

    def test_each_agent_gets_its_own_runtime_paths(self):
        p = self.project(agents=("foo", "bar"))
        a, b = load_config(p, agent="foo"), load_config(p, agent="bar")
        self.assertEqual(a.memory.memory_file, "data/memory/foo/long_term.json")
        self.assertEqual(a.memory.session_dir, "data/sessions/foo")
        self.assertEqual(a.planning.status_file, "data/state/foo/plan_status.json")
        self.assertEqual(a.logging.trace_file, "data/logs/foo/trace.jsonl")
        self.assertEqual(a.metrics.export_path, "metrics/foo/metrics.json")
        self.assertNotEqual(a.memory.memory_file, b.memory.memory_file)
        plain = load_config(p)
        self.assertEqual(plain.memory.memory_file, "data/memory/long_term.json")  # no agent: paths untouched

    def test_explicit_path_in_override_section_is_not_scoped(self):
        p = self.project("[memory:foo]\nmemory_file = elsewhere/mem.json\n")
        self.assertEqual(load_config(p, agent="foo").memory.memory_file, "elsewhere/mem.json")

    def test_unknown_agent_lists_known_agents(self):
        p = self.project(agents=("foo", "bar"))
        with self.assertRaisesRegex(ConfigError, r"agent 'zzz' not found.*bar, foo"):
            load_config(p, agent="zzz")

    def test_invalid_agent_names_rejected(self):
        p = self.project()
        for bad in ("../x", "a b", "a/b", ".hidden"):
            with self.assertRaisesRegex(ConfigError, "invalid agent name"):
                load_config(p, agent=bad)

    def test_mcp_section_parsing(self):
        p = self.project("[mcp]\nautostart = false\ntimeout = 5\nmax_result_chars = 500\nalpha = http://h:1/mcp\n[mcp:foo]\nbeta = https://h2/mcp\n")
        c = load_config(p, agent="foo")
        self.assertEqual((c.mcp.autostart, c.mcp.timeout, c.mcp.max_result_chars), (False, 5, 500))
        self.assertEqual(c.mcp_servers, {"alpha": "http://h:1/mcp", "beta": "https://h2/mcp"})
        self.assertEqual(load_config(p).mcp_servers, {"alpha": "http://h:1/mcp"})

    def test_env_overrides_a_server_url(self):
        p = self.project("[mcp]\nalpha = http://h:1/mcp\n")
        with mock.patch.dict(os.environ, {"AGENTFW_MCP_ALPHA": "http://other:9/mcp"}):
            self.assertEqual(load_config(p).mcp_servers["alpha"], "http://other:9/mcp")

    def test_mcp_validation(self):
        with self.assertRaisesRegex(ConfigError, "must start with http"):
            load_config(self.project("[mcp]\nalpha = ftp://x\n"))
        with self.assertRaisesRegex(ConfigError, "no such server"):
            load_config(self.project("[mcp]\nalpha = http://h:1/mcp\n[agent:foo]\nmcp_servers = alpha, ghost\n"), agent="foo")
        with self.assertRaisesRegex(ConfigError, "max_result_chars"):
            load_config(self.project("[mcp]\nmax_result_chars = 10\n"))

    def test_cli_agent_flag_runs_the_agent_with_the_shared_config(self):
        p = self.project()
        with mock.patch("sys.stdout") as out:
            rc = cli_main(["--config", str(p), "--agent", "foo", "--once", "hello", "--quiet"])
        self.assertEqual(rc, 0)
        self.assertIn("You said: hello", "".join(c.args[0] for c in out.write.call_args_list))
        self.assertTrue((self.tmp / "metrics" / "foo").is_dir())  # per-agent metrics folder

    def test_cli_unknown_agent_is_a_clean_error(self):
        p = self.project()
        self.assertEqual(cli_main(["--config", str(p), "--agent", "nope", "--once", "x", "--quiet"]), 2)


# ---------------------------------------------------------------------------------------------- MCP bridge
class BridgeTests(Base):
    @classmethod
    def setUpClass(cls):
        cls.srv = FakeMCP()

    @classmethod
    def tearDownClass(cls):
        cls.srv.close()

    def setUp(self):
        super().setUp()
        self.srv.calls.clear()

    def config(self, **mcp):
        c = Config(root=self.tmp)
        c.agent.name = "t"
        c.agent.mcp_servers = "fake"
        c.mcp_servers = {"fake": self.srv.url}
        for k, v in mcp.items():
            setattr(c.mcp, k, v)
        return c

    def registry(self, **mcp):
        reg = ToolRegistry()

        @reg.register("current_time", "builtin clock")
        def current_time():
            return "now"

        names = mcp_bridge.register_mcp_servers(reg, self.config(**mcp))
        return reg, names

    def test_tools_from_all_pages_are_registered(self):
        reg, names = self.registry()
        self.assertEqual(set(names), {"echo", "add", "fail", "big", "bigjson", "fake_current_time", "mcp_tool_help"})
        self.assertEqual(reg.call("current_time", {}), "now")  # builtin kept, MCP clone is prefixed

    def test_description_is_short_and_args_are_documented(self):
        reg, _ = self.registry()
        text = reg.describe()
        self.assertIn("- echo: Echo the arguments back.", text)
        self.assertNotIn("Extra detail", text)
        self.assertIn('"text": <string, required; Text to echo.>', text)
        self.assertIn("integer, optional; default 1", text)

    def test_call_returns_the_server_text_and_drops_none(self):
        reg, _ = self.registry()
        out = reg.call("echo", {"text": "hi", "data": None})
        self.assertEqual(json.loads(out), {"text": "hi"})

    def test_sse_reply_is_parsed(self):
        reg, _ = self.registry()
        self.assertEqual(reg.call("add", {"a": 2, "b": 3}), "5")

    def test_string_numbers_and_json_strings_are_coerced(self):
        reg, _ = self.registry()
        self.assertEqual(reg.call("add", {"a": "2", "b": 3.0}), "5")
        out = json.loads(reg.call("echo", {"text": "t", "data": '{"Sun": 1}', "times": "2"}))
        self.assertEqual(out, {"data": {"Sun": 1}, "text": "t", "times": 2})

    def test_argument_errors_are_clear_and_do_not_reach_the_server(self):
        reg, _ = self.registry()
        self.assertRegex(reg.call("add", {"a": 1}), r"ERROR: add failed: missing required argument\(s\) \['b'\]")
        self.assertRegex(reg.call("add", {"a": 1, "b": 2, "c": 3}), r"unknown argument.*\['c'\]")
        self.assertEqual(self.srv.calls, [])

    def test_tool_errors_become_error_results(self):
        reg, _ = self.registry()
        out = reg.call("fail", {})
        self.assertTrue(out.startswith("ERROR: fail failed: boom"), out)

    def test_long_results_are_cut_with_a_note(self):
        reg, _ = self.registry(max_result_chars=500)
        out = reg.call("big", {})
        self.assertLess(len(out), 700)
        self.assertIn("cut 9500 characters", out)

    def test_json_results_are_compacted(self):
        reg, _ = self.registry()
        out = reg.call("echo", {"text": "a b", "data": {"k": [1, 2]}})
        self.assertNotIn("\n", out)
        self.assertEqual(json.loads(out), {"data": {"k": [1, 2]}, "text": "a b"})

    def test_oversized_json_is_shrunk_but_keeps_every_top_level_key(self):
        reg, _ = self.registry(max_result_chars=2000)
        out = reg.call("bigjson", {})
        body, _, note = out.partition("\n[shortened")
        self.assertLessEqual(len(out), 2000)
        doc = json.loads(body)
        self.assertEqual(set(doc), {"intro", "items", "tail"})
        self.assertEqual(doc["tail"]["keep"], "me")
        self.assertTrue(doc["intro"].endswith("…") and "more)" in doc["items"][-1])
        self.assertIn("narrower result", note)

    def test_mcp_tool_help_shows_description_and_schema(self):
        reg, _ = self.registry()
        out = reg.call("mcp_tool_help", {"tool": "echo"})
        self.assertIn("Extra detail that should not reach the short description", out)
        self.assertIn('"required": ["text"]', out)
        self.assertIn("ERROR", reg.call("mcp_tool_help", {"tool": "nope"}))

    def test_session_is_recovered_after_a_server_restart(self):
        client = mcp_bridge.MCPClient(self.srv.url)
        client.list_tools()
        n = self.srv.initializations
        client.session_id = "stale"
        orig = client._post

        def flaky(payload, want_id):
            if payload.get("method") == "tools/call" and client.session_id == "stale":
                raise mcp_bridge._SessionLost()
            return orig(payload, want_id)

        client._post = flaky
        text, err = client.call_tool("add", {"a": 1, "b": 1})
        self.assertEqual((text, err), ("2", False))
        self.assertEqual(self.srv.initializations, n + 1)

    def test_unreachable_server_is_a_config_error_with_a_start_hint(self):
        c = self.config(autostart=False)
        c.mcp_servers = {"fake": "http://127.0.0.1:%d/mcp" % free_port()}
        with self.assertRaisesRegex(ConfigError, r"not running at .*Start it:  python mcp/fake/main.py --http --port"):
            mcp_bridge.register_mcp_servers(ToolRegistry(), c)

    def test_autostart_without_a_server_folder_says_so(self):
        c = self.config()
        c.mcp_servers = {"fake": "http://127.0.0.1:%d/mcp" % free_port()}
        with self.assertRaisesRegex(ConfigError, "does not exist"):
            mcp_bridge.register_mcp_servers(ToolRegistry(), c)

    def test_remote_server_is_never_autostarted(self):
        c = self.config()
        c.mcp_servers = {"fake": "http://203.0.113.9:%d/mcp" % free_port()}
        with self.assertRaisesRegex(ConfigError, "not running"):
            mcp_bridge.register_mcp_servers(ToolRegistry(), c)

    def test_build_registry_adds_mcp_tools_only_for_agents_that_list_servers(self):
        c = self.config()
        c.tools.enabled = "current_time"
        c.tools.workspace = str(self.tmp)
        with_mcp = build_registry(c.tools, self.tmp, c)
        self.assertIn("echo", with_mcp.names)
        c.agent.mcp_servers = ""
        self.assertNotIn("echo", build_registry(c.tools, self.tmp, c).names)
        self.assertNotIn("echo", build_registry(c.tools, self.tmp).names)

    def test_agent_uses_mcp_tools_in_its_loop(self):
        c = self.cfg()
        c.agent.mcp_servers = "fake"
        c.mcp_servers = {"fake": self.srv.url}
        a = self.agent([tool("add", a=20, b="22"), "The answer is 42."], cfg=c)
        self.assertIn("- add: Add two integers.", a.ctx.system if hasattr(a.ctx, "system") else str(a.ctx.build()[0]))
        self.assertEqual(a.run("sum please"), "The answer is 42.")
        results = [e for e in a.events if e["type"] == "tool_result"]
        self.assertEqual([(e["name"], e["ok"], e["result"]) for e in results], [("add", True, "42")])

    def test_cli_runs_an_agent_that_uses_a_server_from_the_shared_config(self):
        d = self.tmp / "agents"
        (d / "foo").mkdir(parents=True)
        (d / "foo" / "prompt.md").write_text("You are foo.")
        (d / "config.env").write_text(BASE_CONFIG + "[mcp]\nfake = %s\n[agent:foo]\nmcp_servers = fake\n" % self.srv.url)
        c = load_config(d / "config.env", agent="foo")
        reg = build_registry(c.tools, c.root, c)
        self.assertIn("big", reg.names)
        with mock.patch("sys.stdout"):
            self.assertEqual(cli_main(["--config", str(d / "config.env"), "--agent", "foo", "--once", "hello", "--quiet"]), 0)


# ---------------------------------------------------------------------------------------------- the real Lal Kitab server
HAVE_LK = (REPO / "mcp" / "lalkitab" / "main.py").is_file() and all(importlib.util.find_spec(m) for m in ("mcp", "swisseph"))


@unittest.skipUnless(HAVE_LK, "needs mcp/lalkitab and its requirements (mcp, pyswisseph) in this Python")
class LalKitabAgentTests(Base):
    """The shipped agents/config.env + agents/lalkitab/ against the real server (started by the bridge on a free port)."""

    def real_cfg(self):
        port = free_port()
        with mock.patch.dict(os.environ, {"AGENTFW_MCP_LALKITAB": "http://127.0.0.1:%d/mcp" % port}):
            c = load_config(agent="lalkitab")
        for sec, key, val in (("memory", "memory_file", "mem.json"), ("memory", "session_dir", "sessions"), ("planning", "status_file", "plan.json"),
                              ("logging", "trace_file", "trace.jsonl"), ("metrics", "export_path", "metrics.json")):
            setattr(getattr(c, sec), key, str(self.tmp / val))
        return c

    def test_agent_has_all_lalkitab_tools_and_uses_them(self):
        c = self.real_cfg()
        prompt = (REPO / c.agent.prompt_file).read_text()
        replies = [tool("lk_get_planet", planet="Saturn"),
                   tool("lk_analyze", placements='{"Ketu": 4, "Sun": 1}', age="26"),
                   tool("lk_cast_teva", birth_datetime="2000-01-01T12:00", latitude="19.076", longitude="72.8777", timezone="Asia/Kolkata"),
                   tool("lk_nope"),
                   "Done."]
        prov = Scripted(replies)
        a = Agent(c, prompt, provider=prov)
        a.events = []
        a.on(a.events.append)
        for t in ("lk_overview", "lk_get_planet", "lk_analyze", "lk_cast_teva", "lk_check_rin", "lk_sleeping", "lk_cycle_position", "mcp_tool_help"):
            self.assertIn(t, a.tools.names)
        self.assertEqual(len([n for n in a.tools.names if n.startswith("lk_")]), 24)
        self.assertEqual(a.run("read this chart"), "Done.")
        res = {e["name"]: e for e in a.events if e["type"] == "tool_result"}
        self.assertTrue(res["lk_get_planet"]["ok"] and "Shani" in res["lk_get_planet"]["result"])
        # events carry only the first 300 characters; the model sees the full result in its messages
        seen = {m["content"].split("]", 1)[0][len("[tool_result:"):]: m["content"] for m in prov.calls[-1] if m["content"].startswith("[tool_result:")}
        analysis = seen["lk_analyze"]
        self.assertTrue(res["lk_analyze"]["ok"] and "matru" in analysis and "Venus" in analysis)  # Ketu in 4 -> matru; age 26 -> Venus slot
        self.assertIn("debts_pattern_found", analysis)
        self.assertIn("sleeping", analysis)
        self.assertLessEqual(len(analysis), c.mcp.max_result_chars + 100)
        self.assertTrue(res["lk_cast_teva"]["ok"] and "Sagittarius" in seen["lk_cast_teva"])
        self.assertFalse(res["lk_nope"]["ok"])
        self.assertIn("lalkitab", c.agent.name)

    def test_server_side_validation_errors_reach_the_model_as_errors(self):
        c = self.real_cfg()
        a = Agent(c, "p", provider=Scripted([tool("lk_get_planet", planet="Pluto"), "ok"]))
        a.events = []
        a.on(a.events.append)
        a.run("x")
        res = [e for e in a.events if e["type"] == "tool_result"][0]
        self.assertFalse(res["ok"])
        self.assertIn("unknown planet", res["result"])

    def test_prompt_mentions_the_honesty_rules(self):
        text = (REPO / "agents" / "lalkitab" / "prompt.md").read_text()
        for needle in ("varshphal", "tier", "Never give medical", "never predict", "harms a person or an animal"):
            self.assertIn(needle.lower(), text.lower(), needle)


if __name__ == "__main__":
    unittest.main()
