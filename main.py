"""Run every MCP server in this repo.

    python main.py               # local: start servers one by one, each in its own process
    python main.py --only kp dasha
    python main.py --combined    # all servers in ONE process on one port (same app Vercel runs)
    python main.py --list

Vercel imports `app` from this file: each server is at https://<project>.vercel.app/<name>/mcp
Vercel cannot run background processes or set memory per server: the whole app shares one function (2 GB on Hobby).

Environment:
    MCP_AUTH_TOKEN   required on Vercel; clients send "Authorization: Bearer <token>"
    MCP_MEM_<NAME>   optional local memory limit in MB for one server, e.g. MCP_MEM_DASHA=600 (default: no limit)
"""

from __future__ import annotations

import argparse
import contextlib
import hmac
import importlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MCP_DIR = ROOT / "mcp"

# name: (folder, server module, local port)
SERVERS: dict[str, tuple[str, str, int]] = {
    "dasha": ("dasha", "dasha_server", 8000),
    "transit": ("transit", "transit_server", 8001),
    "kp": ("kp", "kp_server", 8002),
    "dba": ("DBA", "dba_server", 8003),
    "kundalini": ("kundalini", "kundalini_server", 8004),
    "ashtakavarga": ("ashtakavarga", "av_server", 8005),
    "karma_reincarnation": ("karma_reincarnation", "kr_server", 8006),
    "bnn": ("bnn", "bnn_server", 8007),
    "panchang": ("panchang", "panchang_server", 8008),
    "arudha": ("ArudhaLagna", "arudha_server", 8009),
    "shodasha": ("shodasha", "varga_server", 8010),
    "swapna": ("swapna", "swapna_server", 8011),
    "upapada": ("upapada", "upapada_server", 8012),
    "pastlife": ("pastlife", "pl_server", 8023),
    "chakra": ("chakra", "chakra_server", 8040),
    "prashna": ("prashna", "prashna_server", 8050),
    "karma": ("karma", "karma_server", 8060),
    "tantra": ("tantra", "tantra_server", 8070),
    "matching": ("Matching", "mt_server", 8080),
    "sarvatobhadra": ("Sarvatobhadra", "sbc_server", 8081),
    "lalkitab": ("lalkitab", "lk_server", 8082),
    "samudrika": ("samudrika", "samudrika_server", 8090),
    "yoga": ("yoga_catalogue", "yoga_server", 8091),
    "dosha": ("Dosha", "dosha_server", 8100),
    "vastu": ("vastu", "vastu_server", 8110),
    "mundane": ("mundane", "mundane_server", 8120),
    "nadiamsa": ("Nadiamsa chart (D60-related traditions)", "nadi_server", 8130),
}

# Module names that exist in more than one server folder. They are dropped from the import cache after each load,
# so the next server gets its own copy (the loaded server keeps its references).
SHARED_NAMES = ("state", "places", "astro", "data")


# ---------------------------------------------------------------- combined app (Vercel)

def load_server(name: str):
    folder, module, _ = SERVERS[name]
    path = str(MCP_DIR / folder)
    for shared in SHARED_NAMES:
        sys.modules.pop(shared, None)
    sys.path.insert(0, path)  # stays on the path for imports made later, during tool calls
    try:
        return importlib.import_module(module).mcp
    finally:
        for shared in SHARED_NAMES:
            sys.modules.pop(shared, None)


async def reply(send, status: int, body: dict) -> None:
    data = json.dumps(body).encode()
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(data)).encode())]})
    await send({"type": "http.response.body", "body": data})


class CombinedApp:
    """One ASGI app: /<name>/mcp for every server, / for the list."""

    def __init__(self) -> None:
        self.apps: dict = {}
        self.failed: dict[str, str] = {}
        self._stack: contextlib.AsyncExitStack | None = None

    async def startup(self) -> None:
        from mcp.server.transport_security import TransportSecuritySettings

        if os.getenv("VERCEL"):  # only /tmp is writable there, and it is wiped between instances
            os.environ.setdefault("SWAPNA_JOURNAL", "/tmp/swapna_journal.json")
        self._stack = contextlib.AsyncExitStack()
        for name in SERVERS:  # one by one; a broken server does not stop the others
            try:
                server = load_server(name)
                server.settings.stateless_http = True
                server.settings.json_response = True
                server.settings.streamable_http_path = "/mcp"
                # The default only accepts Host: localhost. Access is controlled by the token instead.
                server.settings.transport_security = TransportSecuritySettings(enable_dns_rebinding_protection=False)
                sub_app = server.streamable_http_app()
                await self._stack.enter_async_context(server.session_manager.run())
                self.apps[name] = sub_app
            except Exception as exc:  # noqa: BLE001
                self.failed[name] = f"{type(exc).__name__}: {exc}"
                print(f"[{name}] failed to load: {self.failed[name]}", file=sys.stderr, flush=True)
        print(f"loaded {len(self.apps)}/{len(SERVERS)} MCP servers", flush=True)

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "lifespan":
            while True:
                message = await receive()
                if message["type"] == "lifespan.startup":
                    await self.startup()
                    await send({"type": "lifespan.startup.complete"})
                elif message["type"] == "lifespan.shutdown":
                    if self._stack:
                        await self._stack.aclose()
                    await send({"type": "lifespan.shutdown.complete"})
                    return
        if scope["type"] != "http":
            return
        path = scope["path"].rstrip("/")
        if path in ("", "/health"):
            await reply(send, 200, {"servers": [f"/{n}/mcp" for n in self.apps], "failed": sorted(self.failed)})
            return
        name, _, rest = path.lstrip("/").partition("/")
        if rest != "mcp" or name not in self.apps:
            await reply(send, 404, {"error": "not found"})
            return
        token = os.getenv("MCP_AUTH_TOKEN")
        if not token and os.getenv("VERCEL"):
            await reply(send, 503, {"error": "set MCP_AUTH_TOKEN in the Vercel project settings"})
            return
        if token:
            sent = dict(scope["headers"]).get(b"authorization", b"")
            if not hmac.compare_digest(sent, f"Bearer {token}".encode()):
                await reply(send, 401, {"error": "unauthorized"})
                return
        await self.apps[name](dict(scope, path="/mcp", raw_path=b"/mcp"), receive, send)


app = CombinedApp()


# ---------------------------------------------------------------- local supervisor

def memory_limit(name: str) -> int | None:
    value = os.getenv(f"MCP_MEM_{name.upper()}")
    return int(value) if value else None


def memory_label(name: str) -> str:
    limit = memory_limit(name)
    return f"{limit} MB" if limit else "no limit"


def rss_mb(pid: int) -> int | None:
    """Resident memory of a process (Linux only; None elsewhere)."""
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) // 1024
    except OSError:
        pass
    return None


def port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def start(name: str) -> subprocess.Popen | None:
    folder, _, port = SERVERS[name]
    if port_open(port):
        print(f"[{name}] port {port} is already in use, skipped", flush=True)
        return None
    proc = subprocess.Popen([sys.executable, str(MCP_DIR / folder / "main.py"), "--http", "--port", str(port)])
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and proc.poll() is None:
        if port_open(port):
            print(f"[{name}] http://127.0.0.1:{port}/mcp  memory {rss_mb(proc.pid) or '?'} MB ({memory_label(name)})", flush=True)
            return proc
        time.sleep(0.2)
    stop(proc)
    print(f"[{name}] did not start", flush=True)
    return None


def stop(proc: subprocess.Popen) -> None:
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def supervise(names: list[str]) -> None:
    """Start servers one by one; restart (up to 3 times) any that exits or goes over its memory limit (if one is set)."""

    def interrupt(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupt)
    running: dict[str, subprocess.Popen] = {}
    restarts = dict.fromkeys(names, 0)
    try:
        for name in names:
            if proc := start(name):
                running[name] = proc
        print(f"\n{len(running)}/{len(names)} servers running. Ctrl+C stops all.", flush=True)
        while running:
            time.sleep(2)
            for name, proc in list(running.items()):
                used = rss_mb(proc.pid)
                limit = memory_limit(name)
                if proc.poll() is None and (used is None or limit is None or used <= limit):
                    continue
                reason = f"exited ({proc.returncode})" if proc.poll() is not None else f"used {used} MB, limit {limit} MB"
                stop(proc)
                del running[name]
                if restarts[name] >= 3:
                    print(f"[{name}] {reason}; giving up after 3 restarts", flush=True)
                    continue
                restarts[name] += 1
                print(f"[{name}] {reason}; restarting", flush=True)
                if new := start(name):
                    running[name] = new
    except KeyboardInterrupt:
        print("\nstopping...", flush=True)
    finally:
        for proc in running.values():
            stop(proc)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run all MCP servers")
    parser.add_argument("--combined", action="store_true", help="one process, one port (what Vercel runs)")
    parser.add_argument("--port", type=int, default=9000, help="port for --combined")
    parser.add_argument("--only", nargs="+", choices=SERVERS, metavar="NAME", help="start only these servers")
    parser.add_argument("--list", action="store_true", help="list servers and ports")
    args = parser.parse_args()

    if args.list:
        for name, (_, _, port) in SERVERS.items():
            print(f"{name:22} port {port:<5} {memory_label(name)}")
    elif args.combined:
        import uvicorn

        uvicorn.run(app, host="127.0.0.1", port=args.port)
    else:
        supervise(args.only or list(SERVERS))


if __name__ == "__main__":
    main()
