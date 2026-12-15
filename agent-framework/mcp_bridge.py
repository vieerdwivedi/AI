"""MCP bridge: lets any agent use tools from MCP servers listed in the shared config, with no third-party dependency.

    agents/config.env
        [mcp]
        lalkitab = http://127.0.0.1:8080/mcp        # server name = streamable-HTTP URL
        [agent:lalkitab]
        mcp_servers = lalkitab                       # this agent gets that server's tools

At start-up the agent connects, lists the server's tools and registers each one in the tool registry (same name, arguments from the tool's JSON schema),
plus one helper `mcp_tool_help(tool)` that shows a tool's full description and schema. If a LOCAL server is not running it is started
(`python mcp/<name>/main.py --http --port <port>`) unless `[mcp] autostart = false`.

The client speaks the MCP streamable-HTTP transport (JSON and SSE replies, paginated tools/list, session recovery) using only the standard library.
"""
from __future__ import annotations

import atexit
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

PROTOCOL = "2025-03-26"
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")


class MCPError(Exception):
    pass


class _SessionLost(Exception):
    pass


# ----------------------------------------------------------------------------------------------- client
class MCPClient:
    def __init__(self, url: str, timeout: float = 60.0, client_name: str = "agent-framework"):
        self.url, self.timeout, self.client_name = url, timeout, client_name
        self.session_id: Optional[str] = None
        self.version = PROTOCOL
        self._id = 0
        self._lock = threading.RLock()
        self._tools: Optional[list] = None
        self._ready = False

    def _post(self, payload: dict, want_id: Optional[int]) -> Optional[dict]:
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
            headers["MCP-Protocol-Version"] = self.version
        req = urllib.request.Request(self.url, data=json.dumps(payload).encode(), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                sid = r.headers.get("Mcp-Session-Id")
                if sid:
                    self.session_id = sid
                ctype = r.headers.get("Content-Type", "")
                body = r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", errors="replace")[:300]
            e.close()
            if e.code == 404 and self.session_id:
                raise _SessionLost() from None
            raise MCPError(f"HTTP {e.code} from {self.url}: {detail}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            raise MCPError(f"cannot reach the MCP server at {self.url}: {e}") from None
        if want_id is None or not body.strip():
            return None
        if "text/event-stream" in ctype:
            return _parse_sse(body, want_id)
        try:
            msg = json.loads(body)
        except json.JSONDecodeError:
            raise MCPError(f"bad response from the MCP server: {body[:200]}") from None
        return msg if isinstance(msg, dict) else None

    def _rpc(self, method: str, params: Optional[dict] = None) -> dict:
        with self._lock:
            self._id += 1
            rid = self._id
        msg: dict = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            msg["params"] = params
        resp = self._post(msg, rid)
        if resp is None:
            raise MCPError(f"no response to {method}")
        if "error" in resp:
            err = resp["error"] or {}
            raise MCPError(str(err.get("message", err)))
        return resp.get("result", {})

    def _init(self) -> None:
        self.session_id = None
        result = self._rpc("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                          "clientInfo": {"name": self.client_name, "version": "1.0"}})
        self.version = result.get("protocolVersion", PROTOCOL)
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"}, None)
        self._ready = True

    def request(self, method: str, params: Optional[dict] = None) -> dict:
        with self._lock:
            if not self._ready:
                self._init()
        try:
            return self._rpc(method, params)
        except _SessionLost:  # the server restarted: new session, retry once
            with self._lock:
                self._ready = False
                self._init()
            return self._rpc(method, params)

    def list_tools(self, refresh: bool = False) -> list:
        if self._tools is not None and not refresh:
            return self._tools
        tools, cursor = [], None
        while True:
            res = self.request("tools/list", {"cursor": cursor} if cursor else {})
            tools += res.get("tools", [])
            cursor = res.get("nextCursor")
            if not cursor:
                break
        self._tools = tools
        return tools

    def call_tool(self, name: str, arguments: dict) -> tuple:
        res = self.request("tools/call", {"name": name, "arguments": arguments})
        parts = [c.get("text", "") for c in res.get("content", []) if isinstance(c, dict) and c.get("type") == "text"]
        text = "\n".join(parts)
        if not text and res.get("structuredContent") is not None:
            text = json.dumps(res["structuredContent"], ensure_ascii=False)
        return text, bool(res.get("isError"))


def _parse_sse(body: str, want_id: int) -> Optional[dict]:
    data, found = [], None
    for line in body.splitlines() + [""]:
        if line.startswith("data:"):
            data.append(line[5:].lstrip())
        elif line.strip() == "" and data:
            try:
                msg = json.loads("\n".join(data))
                if isinstance(msg, dict) and msg.get("id") == want_id:
                    found = msg
            except json.JSONDecodeError:
                pass
            data = []
    return found


# ----------------------------------------------------------------------------------------------- local server start-up
_procs: dict = {}
_start_lock = threading.Lock()


def _port_open(host: str, port: int) -> bool:
    try:
        socket.create_connection((host, port), timeout=0.5).close()
        return True
    except OSError:
        return False


def ensure_server(name: str, url: str, autostart: bool, root: Path) -> None:
    """Make sure something listens on the server's URL; start mcp/<name>/main.py --http for a local URL when allowed."""
    u = urlparse(url)
    host, port = u.hostname or "127.0.0.1", u.port or (443 if u.scheme == "https" else 80)
    if _port_open(host, port):
        return
    hint = f"Start it:  python mcp/{name}/main.py --http --port {port}"
    if not autostart or host not in LOCAL_HOSTS:
        raise MCPError(f"the MCP server {name!r} is not running at {url}. {hint}")
    main = Path(root) / "mcp" / name / "main.py"
    if not main.is_file():
        raise MCPError(f"the MCP server {name!r} is not running at {url} and {main} does not exist. {hint}")
    with _start_lock:
        if _port_open(host, port):
            return
        python = os.environ.get("AGENTFW_MCP_PYTHON") or sys.executable
        proc = subprocess.Popen([python, str(main), "--http", "--port", str(port)], cwd=str(main.parent),
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _procs[name] = proc
        atexit.register(_stop, name)
        deadline = time.time() + 40
        while time.time() < deadline:
            if _port_open(host, port):
                return
            if proc.poll() is not None:
                raise MCPError(f"the MCP server {name!r} exited with code {proc.returncode} while starting "
                               f"(needs its own requirements; set AGENTFW_MCP_PYTHON to a Python that has them). {hint}")
            time.sleep(0.2)
        raise MCPError(f"the MCP server {name!r} did not start within 40 s. {hint}")


def _stop(name: str) -> None:
    proc = _procs.pop(name, None)
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


# ----------------------------------------------------------------------------------------------- schema helpers
def _types(prop: dict) -> set:
    t = set()
    if isinstance(prop.get("type"), str):
        t.add(prop["type"])
    for sub in prop.get("anyOf", []) + prop.get("oneOf", []):
        if isinstance(sub, dict):
            t |= _types(sub)
    t.discard("null")
    return t


def _coerce(value, prop: dict):
    """Models often send numbers and objects as strings; convert them when the schema says so."""
    types = _types(prop)
    if isinstance(value, str) and "string" not in types:
        v = value.strip()
        try:
            if "integer" in types and re.fullmatch(r"-?\d+", v):
                return int(v)
            if ("number" in types or "integer" in types) and re.fullmatch(r"-?\d+(\.\d+)?", v):
                return float(v)
            if "boolean" in types and v.lower() in ("true", "false"):
                return v.lower() == "true"
            if types & {"object", "array"}:
                return json.loads(v)
        except (ValueError, json.JSONDecodeError):
            return value
    if isinstance(value, float) and "integer" in types and value.is_integer():
        return int(value)
    return value


def _first_sentence(text: str, limit: int = 240) -> str:
    text = " ".join((text or "").split())
    m = re.match(r"^(.{20,%d}?[.!?])(\s|$)" % limit, text)
    out = m.group(1) if m else text[:limit]
    return out if len(out) <= limit else out[: limit - 1] + "…"


def _param_doc(name: str, prop: dict, required: bool) -> str:
    types = sorted(_types(prop)) or ["any"]
    bits = ["/".join(types) + (", required" if required else ", optional")]
    if "enum" in prop:
        bits.append("one of " + "|".join(map(str, prop["enum"])))
    if "default" in prop and prop["default"] is not None:
        bits.append(f"default {prop['default']}")
    if prop.get("description"):
        bits.append(_first_sentence(prop["description"], 100))
    return "; ".join(bits)


class MCPToolError(Exception):
    pass


_NARROW = "ask for a narrower result, e.g. one planet or one house"


def _shrink(obj, str_lim: int, list_lim: int):
    """Copy of a JSON value with long strings and long lists cut, so EVERY top-level key stays visible."""
    if isinstance(obj, str):
        return obj if len(obj) <= str_lim else obj[:str_lim] + "…"
    if isinstance(obj, list):
        out = [_shrink(x, str_lim, list_lim) for x in obj[:list_lim]]
        if len(obj) > list_lim:
            out.append(f"…(+{len(obj) - list_lim} more)")
        return out
    if isinstance(obj, dict):
        return {k: _shrink(v, str_lim, list_lim) for k, v in obj.items()}
    return obj


def _fit(text: str, max_chars: int) -> str:
    """JSON results are compacted (no indentation, saves context) and, if still too long, shrunk value by value so no section disappears.
    Other text is cut at the end with a note."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        obj = None
    if isinstance(obj, (dict, list)):
        dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
        out = dump(obj)
        if len(out) <= max_chars:
            return out
        for str_lim, list_lim in ((400, 30), (200, 15), (120, 8), (80, 5), (50, 3)):
            out = dump(_shrink(obj, str_lim, list_lim))
            if len(out) <= max_chars - 120:
                return out + f"\n[shortened: long texts and lists were cut with an ellipsis; {_NARROW}]"
    if len(text) > max_chars:
        return text[:max_chars] + f"\n...[cut {len(text) - max_chars} characters; {_NARROW}]"
    return text


def _make_tool(client: MCPClient, mtool: dict, max_chars: int):
    schema = mtool.get("inputSchema") or {}
    props = schema.get("properties", {}) or {}
    required = set(schema.get("required", []) or [])
    real_name = mtool["name"]

    def fn(**kwargs):
        unknown = [k for k in kwargs if k not in props]
        if unknown:
            raise ValueError(f"unknown argument(s) {unknown}; valid: {sorted(props)}")
        missing = [r for r in required if r not in kwargs]
        if missing:
            raise ValueError(f"missing required argument(s) {missing}; valid: {sorted(props)}")
        args = {k: _coerce(v, props[k]) for k, v in kwargs.items() if v is not None}
        text, is_err = client.call_tool(real_name, args)
        if is_err:
            raise MCPToolError(text or "tool returned an error")
        return _fit(text, max_chars)

    params = {k: _param_doc(k, p, k in required) for k, p in props.items()}
    return fn, _first_sentence(mtool.get("description") or real_name), params


# ----------------------------------------------------------------------------------------------- registration
def register_mcp_servers(reg, cfg) -> list:
    """Add every tool of the servers named in cfg.agent.mcp_servers to `reg`. Returns the registered tool names."""
    from config import ConfigError  # local import: config.py never imports this module

    names: list = []
    helpers: dict = {}  # tool name -> (description, schema)
    for server in cfg.agent.mcp_server_list:
        url = cfg.mcp_servers[server]
        try:
            ensure_server(server, url, cfg.mcp.autostart, cfg.root)
            client = MCPClient(url, float(cfg.mcp.timeout), client_name=f"agent-framework/{cfg.agent.name}")
            tools = client.list_tools()
        except MCPError as e:
            raise ConfigError(f"MCP server {server!r}: {e}") from None
        if not tools:
            raise ConfigError(f"MCP server {server!r} at {url} lists no tools")
        for mt in tools:
            name = mt["name"]
            if name in reg.names or name in names:
                name = f"{server}_{name}"
            fn, desc, params = _make_tool(client, mt, cfg.mcp.max_result_chars)
            reg.register(name, desc, params)(fn)
            names.append(name)
            helpers[name] = (mt.get("description") or "", mt.get("inputSchema") or {})
    if names:
        def mcp_tool_help(tool: str):
            if tool not in helpers:
                raise ValueError(f"unknown tool {tool!r}; MCP tools: {', '.join(helpers)}")
            desc, schema = helpers[tool]
            return f"{tool}: {desc}\nArguments (JSON schema): {json.dumps(schema, ensure_ascii=False)}"

        reg.register("mcp_tool_help", "Full description and argument schema of one MCP tool.", {"tool": "tool name"})(mcp_tool_help)
        names.append("mcp_tool_help")
    return names
