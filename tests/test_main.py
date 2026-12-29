"""Smoke test: every server is served by the combined app with the same tools as when run alone.

    python tests/test_main.py
"""
import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import main  # noqa: E402
from starlette.testclient import TestClient  # noqa: E402

HEADERS = {"accept": "application/json, text/event-stream"}


def rpc(client, name, method, params=None):
    r = client.post(f"/{name}/mcp", headers=HEADERS, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
    assert r.status_code == 200, (name, r.status_code, r.text)
    return r.json()["result"]


def standalone_tools(name):
    folder, module, _ = main.SERVERS[name]
    code = (f"import sys,asyncio,json;sys.path.insert(0,{str(ROOT / 'mcp' / folder)!r});import {module} as m;"
            "print(json.dumps([t.name for t in asyncio.run(m.mcp.list_tools())]))")
    out = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, check=True).stdout
    return json.loads(out.strip().splitlines()[-1])


def run():
    problems, called = [], 0
    with TestClient(main.app) as client:
        assert not main.app.failed, main.app.failed
        for name in main.SERVERS:
            tools = rpc(client, name, "tools/list")["tools"]
            if [t["name"] for t in tools] != standalone_tools(name):
                problems.append(f"{name}: tool list differs")
            for tool in tools:
                if tool["inputSchema"].get("required"):
                    continue
                result = rpc(client, name, "tools/call", {"name": tool["name"], "arguments": {}})
                called += 1
                # a tool that only asks for more input is working
                if result.get("isError") and not re.search(r": ([Gg]ive|provide) ", result["content"][0]["text"]):
                    problems.append(f"{name}.{tool['name']}: {result['content'][0]['text'][:200]}")
        print("memory MB, combined:", main.rss_mb(__import__("os").getpid()))
    print(f"{len(main.SERVERS)} servers, {called} no-argument tools called")
    print("\n".join(problems) or "OK")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(run())
