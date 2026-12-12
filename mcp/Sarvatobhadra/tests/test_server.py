"""End-to-end MCP protocol test: launches main.py over stdio like a real client and calls every tool, including error paths."""

import asyncio
import json
import os
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NATAL = {"date": "1990-05-17", "time": "10:30:15", "latitude": 19.076, "longitude": 72.8777, "timezone": "Asia/Kolkata"}
TRANSIT = {"date": "2026-12-12", "time": "09:00", "latitude": 19.076, "longitude": 72.8777, "timezone": "Asia/Kolkata"}
MANUAL = {"manual_longitudes": {"Sun": 197.0, "Moon": 285.0, "Mars": 100.0, "Mercury": 205.0, "Jupiter": 260.0, "Venus": 230.0, "Saturn": 220.0, "Rahu": 100.0},
          "manual_weekday": "Wednesday"}

EXPECTED = {
    "sarvatobhadra_guide", "get_sbc_grid", "find_sbc_cell", "get_vedha_lines", "get_sbc_transit", "get_natal_references", "analyze_transit_vedha",
    "check_muhurta", "scan_vedha_calendar", "name_to_akshara", "get_special_nakshatras", "compare_vedha_schools",
}

CALLS = {
    "sarvatobhadra_guide": {},
    "get_sbc_grid": {},
    "find_sbc_cell": {"query": "Punarvasu"},
    "get_vedha_lines": {"nakshatra": "Punarvasu"},
    "get_sbc_transit": {"transit": TRANSIT},
    "get_natal_references": {"natal": NATAL, "name": "Rajesh", "karma_tithi": True, "dhana_tithi": True},
    "analyze_transit_vedha": {"transit": TRANSIT, "natal": NATAL, "name": "Rajesh"},
    "check_muhurta": {"muhurta": TRANSIT, "natal": NATAL, "name": "Rajesh"},
    "scan_vedha_calendar": {"start": TRANSIT, "days": 2, "step_hours": 6, "natal": NATAL, "grahas": ["Moon", "Saturn"]},
    "name_to_akshara": {"name": "Rajesh"},
    "get_special_nakshatras": {"janma_nakshatra": "Dhanishta"},
    "compare_vedha_schools": {"transit": TRANSIT, "natal": NATAL},
}


def payload(result):
    if result.structuredContent is not None:
        sc = result.structuredContent
        return sc.get("result", sc) if isinstance(sc, dict) else sc
    return json.loads(result.content[0].text)


async def run_all():
    params = StdioServerParameters(command=sys.executable, args=[os.path.join(ROOT, "main.py")], cwd=ROOT)
    out = {}
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            out["tools"] = {t.name: t for t in (await s.list_tools()).tools}
            out["results"] = {n: await s.call_tool(n, a) for n, a in CALLS.items()}
            out["manual"] = await s.call_tool("analyze_transit_vedha", {"transit": MANUAL, "janma_nakshatra": "Dhanishta", "rasi": "Sagittarius", "tithi": 6, "vara": "Sunday",
                                                                         "special_scheme": None, "grahas": ["Jupiter", "Venus", "Mercury", "Moon"]})
            out["lines_graha"] = await s.call_tool("get_vedha_lines", {"nakshatra": "Mrigashira", "graha": "Mars", "motion": "swift", "school": "classical_single"})
            out["bad_nak"] = await s.call_tool("get_vedha_lines", {"nakshatra": "Foo"})
            out["bad_graha"] = await s.call_tool("get_vedha_lines", {"nakshatra": "Ardra", "graha": "Pluto"})
            out["bad_school"] = await s.call_tool("analyze_transit_vedha", {"transit": TRANSIT, "rasi": "Cancer", "school": "zzz"})
            out["no_refs"] = await s.call_tool("analyze_transit_vedha", {"transit": TRANSIT})
            out["bad_moment"] = await s.call_tool("get_sbc_transit", {"transit": {"date": "2026-12-12"}})
            out["bad_topic"] = await s.call_tool("sarvatobhadra_guide", {"topic": "nope"})
            out["bad_cell"] = await s.call_tool("find_sbc_cell", {"query": "zzz"})
            out["bad_scan"] = await s.call_tool("scan_vedha_calendar", {"start": TRANSIT, "rasi": "Cancer", "step_hours": 0.01})
            out["scan_manual"] = await s.call_tool("scan_vedha_calendar", {"start": MANUAL, "rasi": "Cancer"})
            out["topic"] = await s.call_tool("sarvatobhadra_guide", {"topic": "schools"})
    return out


@pytest.fixture(scope="module")
def out():
    return asyncio.run(run_all())


def test_tool_list(out):
    assert set(out["tools"]) == EXPECTED
    assert all(t.description and len(t.description) > 40 for t in out["tools"].values())


def test_every_tool_succeeds(out):
    for name, res in out["results"].items():
        assert not res.isError, (name, res.content[0].text[:300])
        assert payload(res)


def test_payload_spot_checks(out):
    R = {n: payload(r) for n, r in out["results"].items()}
    assert R["get_sbc_grid"]["total"] == 81 and len(R["get_sbc_grid"]["grid"]) == 9 and R["get_sbc_grid"]["counts"]["nakshatra"] == 28
    assert R["find_sbc_cell"]["matches"][0]["row"] == 5 and R["find_sbc_cell"]["matches"][0]["col"] == 8
    assert R["get_vedha_lines"]["lines"]["front"][-1] == "Moola" and R["get_vedha_lines"]["wall"] == "east"
    t = R["get_sbc_transit"]
    assert {g["graha"] for g in t["grahas"]} == {"Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"}
    assert next(g for g in t["grahas"] if g["graha"] == "Rahu")["nakshatra"] == "Dhanishta" and len(t["grid"]) == 9 and t["weekday"] == "Saturday"
    n = R["get_natal_references"]
    assert n["natal"]["janma_nakshatra"] == "Dhanishta" and any(r["id"] == "karma_tithi" for r in n["references"]) and any(r["id"] == "dhana_tithi" for r in n["references"])
    a = R["analyze_transit_vedha"]
    assert a["summary"]["grade"] in ("clear", "favourable", "mild_caution", "caution", "strong_caution") and len(a["references"]) >= 8
    assert any(r["pierced_by"] for r in a["references"]) and "note" in a["summary"]
    m = R["check_muhurta"]
    assert any(r["id"] == "muhurta_tithi" for r in m["references"]) and any(r["id"] == "muhurta_vara" for r in m["references"])
    sc = R["scan_vedha_calendar"]
    assert sc["samples"] == 9 and sc["windows"] and "resolution_note" in sc
    nm = R["name_to_akshara"]
    assert nm["akshara"] == "र" and nm["akshara_placement"]["cell"]["key"] == "र" and nm["paired_vowel"] == "आ"
    sp = R["get_special_nakshatras"]
    assert set(sp["schemes"]) == {"phaladeepika_28", "rao_27"}
    cmp_ = R["compare_vedha_schools"]
    assert set(cmp_["per_school"]) == {"all_three", "classical_single", "predominance"} and set(cmp_["references"]) == set(cmp_["per_school"])
    assert "schools" in R["sarvatobhadra_guide"] and "limits" in R["sarvatobhadra_guide"]


def test_manual_chart_reproduces_rao_example(out):
    m = payload(out["manual"])
    assert m["transit"]["source"] == "manual"
    by = {r["id"]: {p["graha"] for p in r["pierced_by"]} for r in m["references"]}
    assert {"Jupiter", "Mercury"} <= by["tithi"] and {"Mercury", "Moon"} <= by["janma_nakshatra"] and {"Jupiter", "Venus"} <= by["rasi"]
    assert m["summary"]["tone"] == "favourable"


def test_graha_lines_and_topic(out):
    g = payload(out["lines_graha"])
    assert g["operating_lines"] == {"left": True} and g["lines"]["left"]["struck"] == ["क (ka)", "Cancer", "Leo", "प (pa)", "Chitra"]
    assert payload(out["topic"])["schools"]["classical_single"]


def test_errors_are_clean(out):
    for key in ("bad_nak", "bad_graha", "bad_school", "no_refs", "bad_moment", "bad_topic", "bad_cell", "bad_scan", "scan_manual"):
        assert out[key].isError, key
    assert "Unknown nakshatra" in out["bad_nak"].content[0].text
    assert "graha must be" in out["bad_graha"].content[0].text
    assert "school must be" in out["bad_school"].content[0].text
    assert "No references" in out["no_refs"].content[0].text
    assert "Unknown topic" in out["bad_topic"].content[0].text
    assert "step_hours" in out["bad_scan"].content[0].text
    assert "manual" in out["scan_manual"].content[0].text.lower()
