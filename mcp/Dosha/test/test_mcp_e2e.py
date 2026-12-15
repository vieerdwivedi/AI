"""End-to-end: spawn the real server over stdio and talk MCP to it."""

import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BIRTH = {"date_of_birth": "1990-05-15", "time_of_birth": "10:30", "latitude": 19.076, "longitude": 72.8777, "timezone": "Asia/Kolkata"}
MANUAL = {"manual_lagna": "Aries", "manual_planets": {"Sun": {"sign": "Libra", "degree": 10}, "Moon": {"sign": "Gemini", "degree": 10}, "Mars": {"sign": "Leo", "degree": 10},
                                                       "Mercury": {"sign": "Leo", "degree": 10}, "Jupiter": {"sign": "Scorpio", "degree": 10}, "Venus": {"sign": "Scorpio", "degree": 10},
                                                       "Saturn": {"sign": "Aquarius", "degree": 10}, "Rahu": {"sign": "Aquarius", "degree": 10}}}

EXPECTED_TOOLS = {"get_chart", "scan_doshas", "mangal_dosha", "compare_mangal", "kala_sarpa", "conjunction_doshas", "pitra_dosha", "kemadruma", "gandmool", "gandanta_scan",
                  "sade_sati_status", "sade_sati_timeline", "birth_time_sensitivity", "nakshatra_of_longitude", "gandanta_of_longitude", "list_topics", "get_topic",
                  "explain_dosha", "search_knowledge", "glossary", "list_sources", "list_conventions"}


def _run(coro_fn):
    params = StdioServerParameters(command=sys.executable, args=[os.path.join(ROOT, "main.py")], cwd=ROOT)

    async def go():
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                return await coro_fn(s)

    return asyncio.run(asyncio.wait_for(go(), 90))


def _data(res):
    assert not res.isError, res.content[0].text if res.content else res
    return json.loads(res.content[0].text)


def test_tools_listed_and_documented():
    async def f(s):
        return (await s.list_tools()).tools

    tools = _run(f)
    names = {t.name for t in tools}
    assert EXPECTED_TOOLS <= names, EXPECTED_TOOLS - names
    assert all(t.description and len(t.description) > 20 for t in tools)


def test_scan_birth_and_manual_and_errors():
    async def f(s):
        out = {}
        out["scan"] = _data(await s.call_tool("scan_doshas", {"state": BIRTH}))
        out["manual"] = _data(await s.call_tool("kemadruma", {"state": MANUAL}))
        out["bad_sign"] = await s.call_tool("mangal_dosha", {"state": {**MANUAL, "manual_lagna": "Ophiuchus"}})
        out["bad_tz"] = await s.call_tool("get_chart", {"state": {**BIRTH, "timezone": "Mars/Olympus"}})
        out["bad_arg"] = await s.call_tool("kala_sarpa", {"state": BIRTH, "method": "x"})
        out["bad_date"] = await s.call_tool("sade_sati_status", {"moon_sign": "Aries", "on": "2020-13-45"})
        out["both"] = await s.call_tool("sade_sati_status", {"state": BIRTH, "moon_sign": "Aries"})
        return out

    o = _run(f)
    assert o["scan"]["disclaimer"] and len(o["scan"]["summary"]) == 12
    assert o["manual"]["formed_by_definition"] and o["manual"]["status"] == "present_uncancelled"
    for k in ("bad_sign", "bad_tz", "bad_arg", "bad_date", "both"):
        assert o[k].isError, k


def test_sade_sati_chart_free_and_timeline():
    async def f(s):
        a = _data(await s.call_tool("sade_sati_status", {"moon_sign": "Sagittarius", "on": "2018-06-01"}))
        b = _data(await s.call_tool("sade_sati_timeline", {"moon_sign": "Sagittarius", "start": "2010-01-01", "end": "2030-01-01"}))
        c = _data(await s.call_tool("sade_sati_status", {"state": BIRTH, "on": "2018-06-01"}))
        return a, b, c

    a, b, c = _run(f)
    assert a["phase"] == "sade_sati_peak" and a["in_sade_sati"]
    assert len(b["cycles"]) == 1
    assert c["phase"] == a["phase"]  # the 1990 Mumbai chart has a Sagittarius Moon


def test_knowledge_and_utilities_over_protocol():
    async def f(s):
        t = _data(await s.call_tool("explain_dosha", {"name": "kala sarpa"}))
        n = _data(await s.call_tool("nakshatra_of_longitude", {"longitude": 359.0}))
        g = _data(await s.call_tool("gandanta_of_longitude", {"longitude": 0.5}))
        sens = _data(await s.call_tool("birth_time_sensitivity", {"state": BIRTH, "window_minutes": 30, "step_minutes": 10}))
        return t, n, g, sens

    t, n, g, sens = _run(f)
    assert t["topics"][0]["tier"] == "popular"
    assert n["name"] == "Revati" and n["is_gandmool_nakshatra"] and n["gandanta"]["in_gandanta"]
    assert g["levels"]["narrow"] and not g["levels"]["nakshatra"]
    assert sens["changes"]
