"""End-to-end MCP protocol tests: the real server process over stdio and over streamable-http."""

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client

ROOT = Path(__file__).resolve().parents[1]
MAIN = str(ROOT / "main.py")
EXPECTED = 26


def parse(result):
    """Tool result -> python object (structured content when present, else JSON text)."""
    sc = getattr(result, "structuredContent", None)
    if sc:
        return sc.get("result", sc)
    text = "".join(c.text for c in result.content if getattr(c, "text", None))
    return json.loads(text)


async def exercise(session):
    await session.initialize()
    tools = (await session.list_tools()).tools
    names = {t.name for t in tools}
    assert len(names) == EXPECTED, (len(names), sorted(names))
    for t in tools:
        assert t.description and t.inputSchema.get("type") == "object", t.name

    r = await session.call_tool("get_panchang", {"location": {"place_name": "Mumbai"}, "date": "2026-12-01", "sections": ["panchang"]})
    assert not r.isError
    p = parse(r)
    assert p["panchang"]["tithi"]["at_sunrise"] == 23
    assert p["panchang"]["yoga"]["at_sunrise"] == "Vaidhriti"
    assert "Krishna Ashtami" in p["summary"]

    r = await session.call_tool("get_panchang", {"location": {"place_name": "Nowhereville"}})
    assert r.isError and "gazetteer" in r.content[0].text.lower()

    r = await session.call_tool("get_panchang", {"location": {"latitude": 19.07, "longitude": 72.87}, "date": "2026-12-01", "options": {"ayanamsa": "RAMAN"}, "sections": ["panchang"]})
    assert not r.isError

    r = await session.call_tool("get_festivals", {"location": "Mumbai", "start_date": "2026-11-01", "end_date": "2026-11-30", "categories": ["major"]})
    assert not r.isError, r.content
    names = [e["name"] for e in parse(r)["events"]]
    assert any(n.startswith("Diwali") for n in names), names

    r = await session.call_tool("explain_term", {"term": "tithi"})
    assert "lunar day" in parse(r)["meaning"].lower()

    r = await session.call_tool("find_hindu_date", {"location": {"place_name": "Delhi"}, "month": "Chaitra", "paksha": "Shukla", "tithi": "Navami", "start_date": "2026-01-01"})
    assert parse(r)["dates"][0]["date"] in ("2026-03-26", "2026-03-27")  # Navami at sunrise (festival rule: Madhyahna -> 26th)
    return True


class TestStdio(unittest.TestCase):
    def test_stdio_session(self):
        async def run():
            params = StdioServerParameters(command=sys.executable, args=[MAIN], cwd=str(ROOT))
            async with stdio_client(params) as (r, w):
                async with ClientSession(r, w) as session:
                    return await exercise(session)

        self.assertTrue(asyncio.run(asyncio.wait_for(run(), 120)))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TestHttp(unittest.TestCase):
    def test_http_session(self):
        port = free_port()
        proc = subprocess.Popen([sys.executable, MAIN, "--http", "--port", str(port)], cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            for _ in range(100):
                with socket.socket() as s:
                    if s.connect_ex(("127.0.0.1", port)) == 0:
                        break
                if proc.poll() is not None:
                    self.fail("server exited: " + proc.stderr.read())
                time.sleep(0.1)
            else:
                self.fail("server did not start")

            async def run():
                async with streamablehttp_client(f"http://127.0.0.1:{port}/mcp") as (r, w, _):
                    async with ClientSession(r, w) as session:
                        return await exercise(session)

            self.assertTrue(asyncio.run(asyncio.wait_for(run(), 120)))
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def test_help_flag(self):
        out = subprocess.run([sys.executable, MAIN, "--help"], capture_output=True, text=True, cwd=str(ROOT), timeout=60)
        self.assertEqual(out.returncode, 0)
        self.assertIn("--http", out.stdout)
        self.assertIn("8003", out.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
