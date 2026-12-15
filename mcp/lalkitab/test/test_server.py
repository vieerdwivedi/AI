"""End-to-end over the real MCP protocol: stdio subprocess and a streamable-http server."""
import asyncio
import json
import os
import socket
import subprocess
import sys
import time

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = os.path.join(HERE, "main.py")

EXPECTED_TOOLS = {
    "lk_overview", "lk_history", "lk_limits", "lk_get_planet", "lk_get_house", "lk_friendship", "lk_dignity_tables", "lk_drishti", "lk_list_rin",
    "lk_masnui_table", "lk_cycle_35", "lk_glossary", "lk_concept", "lk_sources", "lk_search", "lk_remedy_themes", "lk_cast_teva", "lk_analyze",
    "lk_planet_in_house", "lk_check_rin", "lk_find_masnui", "lk_sleeping", "lk_cycle_position", "lk_remedy_overview",
}
BIRTH = {"birth_datetime": "1990-05-15T10:30", "latitude": 19.076, "longitude": 72.8777, "timezone": "Asia/Kolkata"}
PL = {"Sun": 1, "Mercury": 1, "Ketu": 4, "Saturn": 4, "Moon": 8}

CALLS = [
    ("lk_overview", {}), ("lk_history", {}), ("lk_limits", {}), ("lk_get_planet", {"planet": "Shani"}), ("lk_get_house", {"house": 7}),
    ("lk_friendship", {}), ("lk_friendship", {"planet": "Sun", "other": "Venus"}), ("lk_dignity_tables", {}), ("lk_drishti", {}), ("lk_list_rin", {}),
    ("lk_masnui_table", {}), ("lk_cycle_35", {}), ("lk_glossary", {}), ("lk_glossary", {"term": "pakka"}), ("lk_concept", {}), ("lk_concept", {"concept": "sleeping"}),
    ("lk_sources", {}), ("lk_search", {"query": "debt mother"}), ("lk_remedy_themes", {}), ("lk_remedy_themes", {"planet": "Rahu"}),
    ("lk_cast_teva", BIRTH), ("lk_analyze", {"placements": PL, "age": 30}), ("lk_analyze", {**BIRTH, "on_date": "2026-12-15"}),
    ("lk_planet_in_house", {"planet": "Moon", "house": 4}), ("lk_check_rin", {"placements": PL}), ("lk_find_masnui", {"placements": PL}),
    ("lk_sleeping", {"placements": PL}), ("lk_cycle_position", {"age": 40}), ("lk_cycle_position", {**{k: BIRTH[k] for k in ("birth_datetime",)}, "on_date": "2026-12-15"}),
    ("lk_remedy_overview", {"placements": PL}),
]
ERROR_CALLS = [
    ("lk_get_planet", {"planet": "Pluto"}), ("lk_get_house", {"house": 13}), ("lk_analyze", {}), ("lk_analyze", {"placements": PL, **BIRTH}),
    ("lk_analyze", {"birth_datetime": "1990-05-15T10:30"}), ("lk_cycle_position", {}), ("lk_glossary", {"term": "zzz"}), ("lk_cast_teva", {**BIRTH, "utc_offset_hours": 5.5}),
    ("lk_check_rin", {"placements": {"Sun": 99}}),
]


def text_of(result):
    return "".join(c.text for c in result.content if getattr(c, "text", None))


def parse(result):
    assert not result.isError, text_of(result)
    return json.loads(text_of(result))


async def exercise(session: ClientSession):
    await session.initialize()
    tools = await session.list_tools()
    names = {t.name for t in tools.tools}
    assert EXPECTED_TOOLS <= names, EXPECTED_TOOLS - names
    for t in tools.tools:
        assert t.description and len(t.description) > 30, t.name
    for name, args in CALLS:
        data = parse(await session.call_tool(name, args))
        assert isinstance(data, dict) and data, name
    for name, args in ERROR_CALLS:
        res = await session.call_tool(name, args)
        assert res.isError, (name, args)
        assert text_of(res), name
    a = parse(await session.call_tool("lk_analyze", {"placements": PL, "age": 30}))
    assert a["cycle"]["current"]["planet"] == "Mars"  # age 30 is in Mars 28-33
    assert {d["id"] for d in a["debts"]["debts_pattern_found"]} == {"matru", "rishtedar"}
    cast = parse(await session.call_tool("lk_cast_teva", BIRTH))
    again = parse(await session.call_tool("lk_analyze", BIRTH))
    order = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
    assert again["teva"] == {str(h): [p for p in order if cast["placements"][p] == h] for h in range(1, 13)}
    prompts = await session.list_prompts()
    assert any(p.name == "read_teva" for p in prompts.prompts)
    res = await session.list_resources()
    assert any(str(r.uri) == "lalkitab://overview" for r in res.resources)


def test_stdio_protocol():
    async def run():
        params = StdioServerParameters(command=sys.executable, args=[MAIN])
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await exercise(s)
    asyncio.run(run())


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_http_protocol():
    port = _free_port()
    proc = subprocess.Popen([sys.executable, MAIN, "--http", "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            with socket.socket() as s:
                s.settimeout(0.2)
                if s.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(0.1)
        else:
            pytest.fail("http server did not start")

        async def run():
            async with streamablehttp_client("http://127.0.0.1:%d/mcp" % port) as (r, w, _):
                async with ClientSession(r, w) as s:
                    await exercise(s)
        asyncio.run(run())
    finally:
        proc.terminate()
        proc.wait(timeout=10)
