"""KP tools for the agent-framework: a tiny dependency-free MCP client plus the `kp_*` tools.

The framework's tools are plain Python functions with short string parameters, and it must stay dependency-free. The KP MCP server has 50 tools
with nested arguments, so the agent does not get 50 tool definitions (that would eat a small context window). It gets six tools:

    kp_set_birth    save (and validate through the server) the person's birth details; every later call reuses them
    kp_birth        show the saved birth details
    kp_list_tools   discover KP tools (names; with a filter: one line each)
    kp_tool_help    the full description and arguments of one KP tool
    kp_call         call any KP tool; `state` is filled from the saved birth, the place of `moment` / `judgment` too
    kp_clear_birth  forget the saved birth

Connection: the KP MCP server (python mcp/kp/main.py --http, default http://127.0.0.1:8002/mcp, env KP_MCP_URL). If it is not running and the URL is local,
the first call starts it (KP_MCP_AUTOSTART=0 turns that off; KP_PYTHON / KP_SERVER_DIR override the interpreter and the server folder).

Load it with   [tools] custom_module = tools/kp_tools.py   and list the six tools in   [tools] enabled.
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
from typing import Any, Optional
from urllib.parse import urlparse

DEFAULT_URL = "http://127.0.0.1:8002/mcp"
PROTOCOL = "2025-03-26"
REPO = Path(__file__).resolve().parents[3]  # tools -> kp-agent -> test -> repo root
MAX_CHARS = 5000
TOOL_NAMES = ("kp_set_birth", "kp_birth", "kp_list_tools", "kp_tool_help", "kp_call", "kp_clear_birth")


class MCPError(Exception):
    pass


# ----------------------------------------------------------------------------------------------- minimal MCP client (streamable HTTP, stdlib only)
class MCPClient:
    def __init__(self, url: str, timeout: float = 300.0):
        self.url, self.timeout = url, timeout
        self.session_id: Optional[str] = None
        self.version = PROTOCOL
        self._id = 0
        self._lock = threading.RLock()
        self._tools: Optional[list[dict]] = None
        self._ready = False

    # -- transport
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
            raise MCPError(f"cannot reach the KP MCP server at {self.url}: {e}") from None
        if want_id is None or not body.strip():
            return None
        if "text/event-stream" in ctype:
            return _parse_sse(body, want_id)
        try:
            msg = json.loads(body)
        except json.JSONDecodeError:
            raise MCPError(f"bad response from the KP MCP server: {body[:200]}") from None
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

    # -- session
    def _init(self) -> None:
        self.session_id = None
        result = self._rpc("initialize", {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "kp-agent", "version": "1.0"}})
        self.version = result.get("protocolVersion", PROTOCOL)
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"}, None)
        self._ready = True

    def ensure(self) -> None:
        with self._lock:
            if not self._ready:
                self._init()

    def request(self, method: str, params: Optional[dict] = None) -> dict:
        self.ensure()
        try:
            return self._rpc(method, params)
        except _SessionLost:  # the server restarted: start a new session and retry once
            with self._lock:
                self._ready = False
                self._init()
            return self._rpc(method, params)

    # -- tools
    def list_tools(self, refresh: bool = False) -> list[dict]:
        if self._tools is not None and not refresh:
            return self._tools
        tools: list[dict] = []
        cursor = None
        while True:
            res = self.request("tools/list", {"cursor": cursor} if cursor else {})
            tools += res.get("tools", [])
            cursor = res.get("nextCursor")
            if not cursor:
                break
        self._tools = tools
        return tools

    def call_tool(self, name: str, arguments: dict) -> tuple[str, bool]:
        res = self.request("tools/call", {"name": name, "arguments": arguments})
        parts = [c.get("text", "") for c in res.get("content", []) if isinstance(c, dict) and c.get("type") == "text"]
        text = "\n".join(parts)
        if not text and res.get("structuredContent") is not None:
            text = json.dumps(res["structuredContent"], ensure_ascii=False)
        return text, bool(res.get("isError"))


class _SessionLost(Exception):
    pass


def _parse_sse(body: str, want_id: int) -> Optional[dict]:
    """Return the JSON-RPC message with id == want_id from a text/event-stream body."""
    data: list[str] = []
    found = None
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


# ----------------------------------------------------------------------------------------------- server start-up
_server_proc: Optional[subprocess.Popen] = None
_start_lock = threading.Lock()


def _port_open(host: str, port: int) -> bool:
    try:
        socket.create_connection((host, port), timeout=0.5).close()
        return True
    except OSError:
        return False


def ensure_server(url: str) -> None:
    """If the KP server is not listening and the URL is local, start `mcp/kp/main.py --http` (unless KP_MCP_AUTOSTART=0)."""
    global _server_proc
    u = urlparse(url)
    host, port = u.hostname or "127.0.0.1", u.port or 8002
    if _port_open(host, port):
        return
    if os.environ.get("KP_MCP_AUTOSTART", "1").strip() == "0" or host not in ("127.0.0.1", "localhost"):
        raise MCPError(f"the KP MCP server is not running at {url}. Start it:  python mcp/kp/main.py --http --port {port}")
    server_dir = Path(os.environ.get("KP_SERVER_DIR", str(REPO / "mcp" / "kp")))
    if not (server_dir / "main.py").is_file():
        raise MCPError(f"the KP MCP server is not running at {url} and {server_dir}/main.py was not found (set KP_SERVER_DIR)")
    with _start_lock:
        if _port_open(host, port):
            return
        py = os.environ.get("KP_PYTHON") or str(next((p for p in (REPO / ".venv" / "bin" / "python", REPO / ".venv" / "Scripts" / "python.exe") if p.is_file()), sys.executable))
        _server_proc = subprocess.Popen([py, "main.py", "--http", "--host", host, "--port", str(port)], cwd=str(server_dir),
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        atexit.register(_stop_server)
        print(f"[kp-agent] started the KP MCP server on port {port} (pid {_server_proc.pid})", file=sys.stderr)
        for _ in range(120):
            if _port_open(host, port):
                return
            if _server_proc.poll() is not None:
                raise MCPError(f"the KP MCP server exited at start-up (code {_server_proc.returncode}); run it by hand to see why: {py} main.py --http")
            time.sleep(0.25)
        raise MCPError("the KP MCP server did not start within 30 s")


def _stop_server() -> None:
    if _server_proc and _server_proc.poll() is None:
        _server_proc.terminate()


# ----------------------------------------------------------------------------------------------- shaping results for a small context window
def _clip(text: str, n: int) -> str:
    return text if len(text) <= n else text[:n] + f"\n...[cut: {len(text)} chars in all]"


def _walk(obj: Any, path: str) -> Any:
    cur = obj
    for part in [p for p in re.split(r"[./]", path) if p != ""]:
        if isinstance(cur, dict):
            if part not in cur:
                raise KeyError(f"no key {part!r}; keys here: {', '.join(list(cur)[:40])}")
            cur = cur[part]
        elif isinstance(cur, list):
            try:
                cur = cur[int(part)]
            except (ValueError, IndexError):
                raise KeyError(f"{part!r} is not a valid index (list of {len(cur)})") from None
        else:
            raise KeyError(f"cannot go into {part!r}: the value is a {type(cur).__name__}")
    return cur


def shape(text: str, path: str = "", max_chars: int = MAX_CHARS) -> str:
    """Compact JSON; if it is longer than max_chars, say what is inside and how to ask for a part (path='key.sub.0')."""
    try:
        obj = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return _clip(str(text), max_chars)
    if path:
        try:
            obj = _walk(obj, path)
        except KeyError as e:
            return f"ERROR: path {path!r}: {e.args[0]}"
    out = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), default=str)
    if len(out) <= max_chars:
        return out
    if isinstance(obj, dict):
        inside = ", ".join(f"{k}({len(json.dumps(v, default=str))})" for k, v in list(obj.items())[:40])
        what = f"an object with keys (size in chars): {inside}"
    elif isinstance(obj, list):
        what = f"a list of {len(obj)} items"
    else:
        what = type(obj).__name__
    return (f"RESULT TOO LONG ({len(out)} chars): {what}. Call kp_call again with path='<key>' (dotted, list items by index, e.g. 'rules.0') "
            f"or a larger max_chars. Start of the result:\n" + out[: max_chars // 2])


# ----------------------------------------------------------------------------------------------- birth details
class Birth:
    FIELDS = ("name", "date_of_birth", "time_of_birth", "place_name", "latitude", "longitude", "timezone")

    def __init__(self, workspace: Path):
        self.file = Path(workspace) / "kp_birth.json"

    def load(self) -> Optional[dict]:
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) and data.get("date_of_birth") else None
        except (OSError, json.JSONDecodeError):
            return None

    def save(self, state: dict) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")

    def clear(self) -> bool:
        try:
            self.file.unlink()
            return True
        except OSError:
            return False


def _num(value: Any, name: str, lo: float, hi: float) -> float:
    try:
        x = float(str(value).strip())
    except ValueError:
        raise ValueError(f"{name} must be a number, got {value!r}") from None
    if not lo <= x <= hi:
        raise ValueError(f"{name} must be between {lo} and {hi}, got {x}")
    return x


def validate_birth(date_of_birth: str, time_of_birth: str, place_name: str, latitude: Any, longitude: Any, timezone: str,
                   name: str = "", ayanamsa: str = "") -> dict:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(date_of_birth).strip()):
        raise ValueError("date_of_birth must be YYYY-MM-DD (local date)")
    if not re.fullmatch(r"\d{1,2}:\d{2}(:\d{2})?", str(time_of_birth).strip()):
        raise ValueError("time_of_birth must be 24-hour HH:MM or HH:MM:SS (local clock time; KP needs the exact time)")
    if not str(timezone).strip() or "/" not in str(timezone):
        raise ValueError("timezone must be an IANA name such as Asia/Kolkata")
    state: dict = {"date_of_birth": str(date_of_birth).strip(), "time_of_birth": str(time_of_birth).strip(), "place_name": str(place_name).strip() or "unknown",
                   "latitude": _num(latitude, "latitude", -90, 90), "longitude": _num(longitude, "longitude", -180, 180), "timezone": str(timezone).strip()}
    if str(name).strip():
        state["name"] = str(name).strip()
    if str(ayanamsa).strip():
        state["options"] = {"ayanamsa": str(ayanamsa).strip()}
    return state


# ----------------------------------------------------------------------------------------------- registration
def register(registry, workspace: Path) -> None:
    url = os.environ.get("KP_MCP_URL", DEFAULT_URL)
    client = MCPClient(url)
    birth = Birth(workspace)
    registry.kp_client = client  # tests and callers can reach the client

    def connect() -> MCPClient:
        ensure_server(url)
        client.ensure()
        return client

    def tool_by_name(name: str) -> Optional[dict]:
        return next((t for t in connect().list_tools() if t.get("name") == name), None)

    def schema_props(tool: dict) -> dict:
        return (tool.get("inputSchema") or {}).get("properties", {}) or {}

    @registry.register("kp_set_birth",
                       "Save the person's birth details (validated by the KP server) so every later KP call uses them. Needs the EXACT local birth time.",
                       {"date_of_birth": "YYYY-MM-DD", "time_of_birth": "24h HH:MM[:SS] local", "place_name": "e.g. Mumbai, IN",
                        "latitude": "north positive", "longitude": "east positive", "timezone": "IANA, e.g. Asia/Kolkata",
                        "name": "optional label", "ayanamsa": "optional: KP_NEW (default), KP_OLD, LAHIRI, RAMAN, LAHIRI_1940"})
    def kp_set_birth(date_of_birth: str, time_of_birth: str, place_name: str, latitude, longitude, timezone: str, name: str = "", ayanamsa: str = ""):
        try:
            state = validate_birth(date_of_birth, time_of_birth, place_name, latitude, longitude, timezone, name, ayanamsa)
        except ValueError as e:
            return f"ERROR: {e}"
        text, is_err = connect().call_tool("get_kp_chart", {"state": state, "detail": "basic"})
        if is_err:
            return f"ERROR: the KP server rejected these birth details: {_clip(text, 400)}"
        try:
            chart = json.loads(text)
            asc = chart["ascendant"]
            moon = next(p for p in chart["planets"] if p["planet"] == "Moon")
            c1 = chart["cusps"][0]
            summary = (f"Lagna {asc['sign']} {asc['dms']} (star {c1['star_lord']}, sub {c1['sub_lord']}); Moon {moon['sign']} {moon['dms']} "
                       f"(star {moon['star_lord']}, sub {moon['sub_lord']}); ayanamsa {chart['ayanamsa']['name']}; house system {chart['house_system_used']}")
        except (KeyError, StopIteration, json.JSONDecodeError):
            summary = "the server accepted the details"
        birth.save(state)
        return f"Saved. {summary}. Check the Lagna and Moon sign for plausibility; every KP tool now uses these details."

    @registry.register("kp_birth", "Show the saved birth details (or say that none are saved).")
    def kp_birth():
        b = birth.load()
        return json.dumps(b, ensure_ascii=False) if b else "NONE saved. Ask the user for date (YYYY-MM-DD), exact time, place and timezone, then call kp_set_birth."

    @registry.register("kp_clear_birth", "Forget the saved birth details.")
    def kp_clear_birth():
        return "Birth details cleared." if birth.clear() else "No birth details were saved."

    @registry.register("kp_list_tools",
                       "Discover KP tools. Without `contains` it lists the names only; with a word (e.g. 'marriage', 'dasha', 'horary', 'rectify') it gives one line each.",
                       {"contains": "optional filter on name or description"})
    def kp_list_tools(contains: str = ""):
        tools = connect().list_tools()
        needle = str(contains).strip().lower()
        if not needle:
            return f"{len(tools)} KP tools: " + ", ".join(t["name"] for t in tools) + ". Use kp_list_tools(contains=...) for one-line descriptions, kp_tool_help(name) for arguments."
        hits = [t for t in tools if needle in t["name"].lower() or needle in (t.get("description") or "").lower()]
        if not hits:
            return f"No KP tool matches {contains!r}. Try kp_list_tools() for all names."
        lines = []
        for t in hits[:40]:
            first = re.split(r"(?<=[.!?])\s", (t.get("description") or "").strip().replace("\n", " "), maxsplit=1)[0]
            lines.append(f"- {t['name']}: {first[:140]}")
        return "\n".join(lines)

    @registry.register("kp_tool_help", "Full description and arguments of one KP tool (call this before kp_call when unsure of the arguments).",
                       {"name": "KP tool name"})
    def kp_tool_help(name: str):
        t = tool_by_name(str(name).strip())
        if not t:
            return f"ERROR: no KP tool named {name!r}. Use kp_list_tools."
        props = schema_props(t)
        required = set((t.get("inputSchema") or {}).get("required", []))
        lines = [(t.get("description") or "").strip()[:900], "", "Arguments (kp_call fills `state` from the saved birth, and the place of `moment` / `judgment`):"]
        for k, v in props.items():
            ty = v.get("type") or ("one of " + "/".join(str(x.get("type", "?")) for x in v.get("anyOf", [])) if v.get("anyOf") else "object" if "$ref" in v else "?")
            desc = (v.get("description") or "").strip().replace("\n", " ")[:160]
            lines.append(f"- {k} ({ty}{', required' if k in required else ''}){': ' + desc if desc else ''}")
        defs = (t.get("inputSchema") or {}).get("$defs", {})
        for dname in ("MomentState",):
            if dname in defs and any(k in props for k in ("moment", "judgment", "a", "b")):
                req = defs[dname].get("required", [])
                lines.append(f"- moment/judgment object fields: {', '.join(defs[dname].get('properties', {}))} (required: {', '.join(req)})")
        return "\n".join(lines)

    @registry.register("kp_call",
                       "Call a KP MCP tool. `state` is filled from the saved birth. Output is compact JSON; if it is long you get the keys and can ask for a part with `path`.",
                       {"tool": "KP tool name, e.g. judge_event", "arguments": "JSON object of the tool's arguments (no `state` needed)",
                        "path": "optional dotted path into the result, e.g. 'csl' or 'rules.0'", "max_chars": f"optional output limit (default {MAX_CHARS})"})
    def kp_call(tool: str, arguments=None, path: str = "", max_chars: int = MAX_CHARS):
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments) if arguments.strip() else {}
            except json.JSONDecodeError:
                return "ERROR: `arguments` must be a JSON object"
        args = dict(arguments or {})
        if not isinstance(arguments or {}, dict):
            return "ERROR: `arguments` must be a JSON object"
        try:
            limit = max(500, min(int(max_chars), 40000))
        except (TypeError, ValueError):
            limit = MAX_CHARS
        t = tool_by_name(str(tool).strip())
        if not t:
            return f"ERROR: no KP tool named {tool!r}. Use kp_list_tools."
        props = schema_props(t)
        saved = birth.load()
        if "state" in props and "state" not in args:
            if not saved:
                return "ERROR: no birth details saved. Ask the user for date, exact time, place and timezone, then call kp_set_birth."
            args["state"] = saved
        if saved:
            for key in ("moment", "judgment"):
                if key in props and isinstance(args.get(key), dict):
                    for k in ("place_name", "latitude", "longitude", "timezone"):
                        if args[key].get(k) in (None, "") and saved.get(k) not in (None, ""):
                            args[key][k] = saved[k]
        text, is_err = connect().call_tool(t["name"], args)
        if is_err:
            return "ERROR: " + _clip(text, 800)
        return shape(text, str(path or ""), limit)
