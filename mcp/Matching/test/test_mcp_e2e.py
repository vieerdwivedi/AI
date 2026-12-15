"""End-to-end test over the real MCP protocol (stdio subprocess): lists tools, calls EVERY tool, checks results and error handling.

    /workspaces/AI/.venv/bin/python mcp/Matching/test/test_mcp_e2e.py
"""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = str(Path(__file__).resolve().parent.parent / "main.py")
BRIDE_STAR = {"name": "Bride", "moon_nakshatra": "Shravana", "moon_pada": 3}
GROOM_STAR = {"name": "Groom", "moon_nakshatra": "Chitra", "moon_pada": 1}
BIRTH_A = {"name": "Asha", "date_of_birth": "1994-02-11", "time_of_birth": "06:45", "latitude": 19.076, "longitude": 72.8777, "timezone": "Asia/Kolkata"}
BIRTH_B = {"name": "Ravi", "date_of_birth": "1991-09-03", "time_of_birth": "21:10", "latitude": 28.6139, "longitude": 77.209, "timezone": "Asia/Kolkata"}
MANUAL = {"moon_nakshatra": "Ashwini", "moon_pada": 1, "manual_lagna": "Aries", "manual_planets": {"Mars": "Aries", "Venus": "Cancer", "Jupiter": "Taurus"}}

EXPECTED_TOOLS = {"moon_position", "ashtakoota", "dashakoota", "mangal_dosha", "mangal_dosha_pair", "seventh_house", "full_matching_report", "compare_variants",
                  "find_compatible_stars", "dasha_compatibility", "explain_koota", "nakshatra_lookup", "list_sources"}

OK_CALLS = [
    ("moon_position", {"person": BIRTH_A}),
    ("moon_position", {"person": BRIDE_STAR}),
    ("moon_position", {"person": {"moon_longitude": 123.4}}),
    ("ashtakoota", {"bride": BRIDE_STAR, "groom": GROOM_STAR}),
    ("ashtakoota", {"bride": BIRTH_A, "groom": BIRTH_B, "vashya_table": "astroyogi", "gana_table": "symmetric", "both_orientations": True}),
    ("dashakoota", {"bride": BRIDE_STAR, "groom": GROOM_STAR}),
    ("dashakoota", {"bride": BIRTH_A, "groom": BIRTH_B, "dina_extra_counts": True, "stree_deergha_threshold": 7, "neutral_lords_agree": True}),
    ("mangal_dosha", {"person": BIRTH_A}),
    ("mangal_dosha", {"person": MANUAL, "houses": "without_second", "references": "lagna"}),
    ("mangal_dosha_pair", {"first": BIRTH_A, "second": BIRTH_B}),
    ("seventh_house", {"person": BIRTH_B}),
    ("full_matching_report", {"bride": BIRTH_A, "groom": BIRTH_B}),
    ("full_matching_report", {"bride": BRIDE_STAR, "groom": GROOM_STAR}),
    ("compare_variants", {"bride": BRIDE_STAR, "groom": GROOM_STAR}),
    ("find_compatible_stars", {"person": BRIDE_STAR, "role": "bride", "top_n": 5, "exclude_nadi_dosha": True}),
    ("dasha_compatibility", {"first": BIRTH_A, "second": BIRTH_B, "on_date": "2026-12-15"}),
    ("explain_koota", {"name": "Nadi"}),
    ("explain_koota", {"name": "Rajju"}),
    ("nakshatra_lookup", {"nakshatra": "Rohini"}),
    ("nakshatra_lookup", {}),
    ("list_sources", {}),
]

BAD_CALLS = [
    ("ashtakoota", {"bride": {"name": "x"}, "groom": GROOM_STAR}),                                   # no Moon source
    ("ashtakoota", {"bride": {"moon_nakshatra": "Nope", "moon_pada": 1}, "groom": GROOM_STAR}),      # unknown nakshatra
    ("ashtakoota", {"bride": BRIDE_STAR, "groom": GROOM_STAR, "vashya_table": "zzz"}),
    ("mangal_dosha", {"person": BRIDE_STAR}),                                                           # needs a chart
    ("dasha_compatibility", {"first": BRIDE_STAR, "second": BIRTH_B}),                                  # needs birth data
    ("find_compatible_stars", {"person": BRIDE_STAR, "role": "spouse"}),
    ("explain_koota", {"name": "bogus"}),
    ("moon_position", {"person": {**BIRTH_A, "timezone": "Mars/Base"}}),
]


def _payload(result):
    text = "".join(c.text for c in result.content if getattr(c, "type", "") == "text")
    return text


async def main() -> int:
    params = StdioServerParameters(command=sys.executable, args=[SERVER])
    failures: list[str] = []
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = {t.name: t for t in (await s.list_tools()).tools}
            if set(tools) != EXPECTED_TOOLS:
                failures.append(f"tool set differs: missing {EXPECTED_TOOLS - set(tools)}, extra {set(tools) - EXPECTED_TOOLS}")
            for name, t in tools.items():
                if len(t.description or "") < 40:
                    failures.append(f"{name}: description too short")
                if t.inputSchema.get("type") != "object":
                    failures.append(f"{name}: bad input schema")
            called = set()
            for name, args in OK_CALLS:
                res = await s.call_tool(name, args)
                called.add(name)
                if res.isError:
                    failures.append(f"{name} {list(args)} errored: {_payload(res)[:200]}")
                    continue
                data = json.loads(_payload(res))
                if not data:
                    failures.append(f"{name}: empty result")
            if called != EXPECTED_TOOLS:
                failures.append(f"not every tool exercised: {EXPECTED_TOOLS - called}")

            # content checks on the worked example
            res = await s.call_tool("ashtakoota", {"bride": BRIDE_STAR, "groom": GROOM_STAR})
            d = json.loads(_payload(res))
            if d["total"] != 17.5 or d["max"] != 36:
                failures.append(f"ashtakoota worked example gave {d['total']}")
            res = await s.call_tool("full_matching_report", {"bride": BIRTH_A, "groom": BIRTH_B})
            d = json.loads(_payload(res))
            if "pair" not in d["mangal_dosha"] or "seventh_house" not in d:
                failures.append("full report with birth data lacks mangal pair / 7th house")
            res = await s.call_tool("find_compatible_stars", {"person": BRIDE_STAR, "top_n": 5})
            d = json.loads(_payload(res))
            if len(d["top"]) != 5 or d["candidates_considered"] != 108:
                failures.append("find_compatible_stars shape wrong")

            for name, args in BAD_CALLS:
                res = await s.call_tool(name, args)
                if not res.isError:
                    failures.append(f"{name} {list(args)} should have failed but returned OK")
                elif "Traceback" in _payload(res):
                    failures.append(f"{name}: leaked a traceback")
    if failures:
        print("FAIL")
        for f in failures:
            print(" -", f)
        return 1
    print(f"OK: {len(EXPECTED_TOOLS)} tools, {len(OK_CALLS)} good calls, {len(BAD_CALLS)} rejected calls")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))


def test_mcp_end_to_end():
    assert asyncio.run(main()) == 0
