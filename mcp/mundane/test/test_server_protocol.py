"""Tool registry and end-to-end calls through the FastMCP layer."""
import asyncio
import json

import pytest

import mundane_server as S

EXPECTED = {
    "mundane_overview", "list_topics", "get_topic", "get_mundane_houses", "get_mundane_planets", "get_glossary", "get_sources", "get_evidence_and_limits",
    "search_knowledge", "get_planet_positions", "cast_chart", "list_solar_ingresses", "get_ingress_chart", "find_lunations", "list_eclipses",
    "get_eclipse_chart", "find_planet_aspects", "get_planet_ingresses", "get_planet_stations", "get_great_conjunctions", "get_cycle_state",
    "get_barbault_index", "get_mundane_snapshot", "list_world_charts", "get_world_chart", "transits_to_chart", "get_planetary_returns",
    "get_samvatsara", "get_ugadi", "get_nava_nayaka", "get_sun_nakshatra_entry", "get_kurma_chakra", "get_graha_yuddha",
}


def call(name, **args):
    res = asyncio.run(S.mcp.call_tool(name, args))
    content = res[0] if isinstance(res, tuple) else res
    return json.loads(content[0].text)


def test_registry():
    names = {t.name for t in asyncio.run(S.mcp.list_tools())}
    assert names == EXPECTED
    for t in asyncio.run(S.mcp.list_tools()):
        assert t.description and len(t.description) > 20, t.name


def test_knowledge_tools():
    assert "evidence" in call("get_evidence_and_limits")["bottom_line"].lower()
    assert call("get_topic", topic="kurma chakra")["id"] == "kurma_chakra"
    assert len(call("get_mundane_houses")["houses"]) == 12
    assert call("search_knowledge", query="saros eclipse")["results"]
    assert all(s["status"] for s in call("get_sources")["sources"])


def test_calc_tools_end_to_end():
    r = call("get_ingress_chart", year=2026, ingress="aries", latitude=28.61, longitude=77.21, tz="Asia/Kolkata")
    assert r["time"]["local"].startswith("2026-03-20T20:1")
    assert r["preceding_lunation"]["type"] == "new moon"
    sid = call("get_ingress_chart", year=2026, ingress="aries", latitude=28.61, longitude=77.21, tz="Asia/Kolkata", zodiac="sidereal", house_system="whole_sign")
    assert sid["time"]["local"].startswith("2026-04-14T09:30") and sid["planets"]["Sun"]["rashi"] == "Mesha"
    snap = call("get_mundane_snapshot", on_date="2026-12-15", tz="Asia/Kolkata", months_ahead=6)
    assert snap["slow_planets"]["Saturn"]["sign"] == "Aries" and 0 < snap["barbault_index"] < 1800
    assert any(e["body"] == "solar eclipse" for e in call("list_eclipses", start="2027-01-01", end="2027-12-31")["eclipses"])
    assert call("get_planet_positions", when="2026-12-15", zodiac="sidereal", planets=["Moon"])["planets"]["Moon"]["nakshatra"]
    assert call("find_lunations", start="2026-12-01", end="2027-01-15")["lunations"]
    assert call("get_planet_stations", planet="Mercury", start="2026-01-01", end="2026-12-31")["stations"]
    assert call("get_eclipse_chart", near="2026-08-01", latitude=40.4, longitude=-3.7, kind="solar")["eclipse"]["type"] == "total"
    assert call("get_barbault_index", start="2026-12-15")["index"] > 0
    assert call("get_planet_ingresses", planet="Jupiter", start="2026-01-01", end="2027-12-31")["ingresses"]
    assert call("find_planet_aspects", planet_a="Jupiter", planet_b="Saturn", start="2020-01-01", end="2041-01-01")["events"]


def test_vedic_tools_end_to_end():
    assert call("get_samvatsara", year=2026)["samvatsara"] == "Parabhava"
    nn = call("get_nava_nayaka", year=2026)
    assert nn["roles"]["raja"]["lord"] == "Jupiter" and "caveats" in nn
    assert call("get_kurma_chakra")["nine_divisions"]
    assert call("get_sun_nakshatra_entry", year=2026, tz="Asia/Kolkata")["nakshatra"] == "Ardra"
    assert call("get_ugadi", year=2026)["ugadi_sunrise"]["date_local"] in ("2026-03-19", "2026-03-20")
    assert call("get_graha_yuddha", start="2026-01-01", end="2026-06-01")["wars"]
    assert call("list_world_charts")["charts"]
    assert call("get_world_chart", chart_id="israel_1948")["ascendant"]["sign"]
    assert call("transits_to_chart", chart_id="india_independence", on_date="2026-12-15", zodiac="sidereal", house_system="whole_sign")["contacts"] is not None
    assert call("get_planetary_returns", planet="Saturn", chart_id="usa_sibly", start="2035-01-01", end="2046-01-01")["returns"]


def test_errors_are_clean():
    for name, args in [("get_ingress_chart", dict(year=2026, ingress="nope", latitude=0, longitude=0)),
                       ("get_planet_positions", dict(zodiac="martian")),
                       ("get_topic", dict(topic="zzz")),
                       ("get_kurma_chakra", dict(nakshatra="Foo")),
                       ("list_eclipses", dict(start="2026-01-01", end="2090-01-01")),
                       ("get_planet_stations", dict(planet="Sun"))]:
        with pytest.raises(Exception) as exc:
            asyncio.run(S.mcp.call_tool(name, args))
        assert "Traceback" not in str(exc.value)
