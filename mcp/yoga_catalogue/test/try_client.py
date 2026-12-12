"""Smoke test: run the Yoga Catalogue MCP server and call it through a real MCP client.

Run:  python mcp/yoga_catalogue/test/try_client.py            # stdio: the client launches the server
      python mcp/yoga_catalogue/test/try_client.py --http     # streamable-http: the client launches it on a free port first
"""

import asyncio
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client

SERVER = str(Path(__file__).resolve().parent.parent / "main.py")

# (tool, arguments, expect_error, substring that must appear in the result text)
CALLS = [
    ("list_categories", {}, False, "total_poses"),
    ("list_poses", {"difficulty": "advanced"}, False, "headstand"),
    ("list_poses", {"category": "balance", "goal": "focus"}, False, "tree"),
    ("search_poses", {"query": "tight hips"}, False, "garland"),
    ("get_pose", {"name": "Adho Mukha Svanasana"}, False, "downward-dog"),
    ("get_pose", {"name": "child's pose"}, False, "Balasana"),
    ("get_counterposes", {"name": "headstand"}, False, "childs-pose"),
    ("list_sequences", {"goal": "sleep"}, False, "evening-wind-down"),
    ("get_sequence", {"name": "sun-salutation-a"}, False, "Chaturanga"),
    ("build_practice", {"goal": "sleep", "level": "beginner", "duration_minutes": 20}, False, "Legs Up the Wall"),
    ("build_practice", {"goal": "strength", "level": "advanced", "duration_minutes": 45}, False, "Crow"),
    ("get_pose", {"name": "zzz not a pose zzz"}, True, "No pose found"),
    ("list_poses", {"category": "bogus"}, True, "Unknown category"),
    ("build_practice", {"goal": "relax", "duration_minutes": 1}, True, "between 5 and 90"),
]


def _text(res) -> str:
    return "".join(getattr(c, "text", "") for c in res.content)


async def run(session: ClientSession) -> int:
    await session.initialize()
    tools = (await session.list_tools()).tools
    resources = (await session.list_resources()).resources
    templates = (await session.list_resource_templates()).resourceTemplates
    prompts = (await session.list_prompts()).prompts
    print(f"tools: {len(tools)}  resources: {len(resources)}  templates: {len(templates)}  prompts: {len(prompts)}")
    bad = 0 if (len(tools), len(resources), len(templates), len(prompts)) == (8, 2, 2, 1) else 1
    if bad:
        print("FAIL unexpected capability counts")

    for name, args, expect_err, needle in CALLS:
        res = await session.call_tool(name, args)
        text = _text(res)
        ok = bool(res.isError) == expect_err and needle in text
        bad += not ok
        print(f"{'ok ' if ok else 'FAIL'} {name}({json.dumps(args)[:70]}) -> {'ERR ' if res.isError else ''}{text[:70]!r}")

    pose = await session.read_resource("yoga://pose/tree")
    ok = "Vrksasana" in pose.contents[0].text
    bad += not ok
    print(f"{'ok ' if ok else 'FAIL'} read_resource yoga://pose/tree")
    seqs = await session.read_resource("yoga://sequences")
    ok = len(json.loads(seqs.contents[0].text)) == 8
    bad += not ok
    print(f"{'ok ' if ok else 'FAIL'} read_resource yoga://sequences")
    prompt = await session.get_prompt("plan_practice", {"goal": "back_care", "minutes": "25", "limitations": "sore wrists"})
    ok = "sore wrists" in prompt.messages[0].content.text
    bad += not ok
    print(f"{'ok ' if ok else 'FAIL'} get_prompt plan_practice")
    print("ALL OK" if not bad else f"{bad} FAILED")
    return bad


async def over_stdio() -> int:
    params = StdioServerParameters(command=sys.executable, args=[SERVER])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            return await run(session)


async def over_http() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([sys.executable, SERVER, "--http", "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        async with streamablehttp_client(f"http://127.0.0.1:{port}/mcp") as (read, write, _):
            async with ClientSession(read, write) as session:
                return await run(session)
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    sys.exit(1 if asyncio.run(over_http() if "--http" in sys.argv else over_stdio()) else 0)
