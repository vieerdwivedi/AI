"""Live panel of the client apps using this MCP server. Kept in memory only."""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import time

IDLE = int(float(os.environ.get("MCP_IDLE_MINUTES", "2")) * 60)
TTY = sys.stdout.isatty()
COLOR = TTY and "NO_COLOR" not in os.environ


def paint(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if COLOR else text


def _clean(value, limit: int = 60) -> str:
    """Client-supplied text: drop control characters so it cannot mess with the terminal."""
    return "".join(c for c in str(value) if c.isprintable())[:limit]


class Monitor:
    def __init__(self, app):
        self.app = app
        self.clients: dict[str, dict] = {}
        self.drawn = 0  # lines the panel currently occupies
        self.reaper = None

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("method") != "POST":
            return await self.app(scope, receive, send)

        messages, body = [], b""
        while True:
            msg = await receive()
            messages.append(msg)
            body += msg.get("body", b"")
            if msg["type"] != "http.request" or not msg.get("more_body"):
                break

        try:
            self._record(scope, body)
        except Exception as e:  # monitoring must never break a request
            print(f"  monitor error: {e}", flush=True)
            self.drawn = 0

        if self.reaper is None:
            self.reaper = asyncio.create_task(self._expire())

        async def replay():
            return messages.pop(0) if messages else await receive()

        return await self.app(scope, replay, send)

    def _record(self, scope, body: bytes) -> None:
        headers = {k.decode("latin-1"): v.decode("latin-1") for k, v in scope.get("headers", [])}
        agent = _clean(headers.get("user-agent", "unknown"))
        data = json.loads(body or b"{}")
        for rpc in data if isinstance(data, list) else [data]:
            if not rpc.get("method"):
                continue
            c = self.clients.setdefault(agent, {"name": agent, "tools": 0, "last_tool": "-"})
            params = rpc.get("params") or {}
            if rpc["method"] == "initialize":
                info = params.get("clientInfo") or {}
                c["name"] = _clean(f"{info.get('name', agent)} {info.get('version', '')}".strip(), 30)
            if rpc["method"] == "tools/call":
                c["tools"] += 1
                c["last_tool"] = _clean(params.get("name", "?"), 24)
            c["seen"] = time.time()
        self._draw()

    async def _expire(self) -> None:
        while True:
            await asyncio.sleep(5)
            gone = [k for k, c in self.clients.items() if time.time() - c.get("seen", 0) > IDLE]
            for k in gone:
                del self.clients[k]
            if gone:
                self._draw()

    def _draw(self) -> None:
        width = shutil.get_terminal_size((100, 20)).columns - 1  # never wrap, or redraw miscounts
        rows = [("1", f"  Connected clients: {len(self.clients)}")]
        rows += [("32", f"  ● {c['name'][:30]:<30}  tools: {c['tools']:<4}  last: {c['last_tool']}")
                 for c in self.clients.values()]
        if TTY and self.drawn:
            sys.stdout.write(f"\033[{self.drawn}F\033[J")  # back to panel start, erase it
        for color, text in rows:
            sys.stdout.write(paint(color, text[:width]) + "\n")
        sys.stdout.flush()
        self.drawn = len(rows)
