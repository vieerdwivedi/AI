"""Live check against a running server:  python mcp/Sarvatobhadra/main.py --http   then   python mcp/Sarvatobhadra/tests/try_client.py [url]"""
import asyncio
import json
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080/mcp"
NATAL = {"date": "1990-05-17", "time": "10:30:15", "latitude": 19.076, "longitude": 72.8777, "timezone": "Asia/Kolkata"}


async def main() -> None:
    async with streamablehttp_client(URL) as (r, w, _):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = [t.name for t in (await s.list_tools()).tools]
            print(len(tools), "tools:", tools)
            res = await s.call_tool("analyze_transit_vedha", {"transit": {"now": True, "latitude": 19.076, "longitude": 72.8777, "timezone": "Asia/Kolkata"}, "natal": NATAL, "name": "Rajesh"})
            sc = res.structuredContent or json.loads(res.content[0].text)
            sc = sc.get("result", sc)
            print("error:", res.isError, "| transit:", sc["transit"]["local"], sc["transit"]["weekday"], "| grade:", sc["summary"]["grade"], "| tone:", sc["summary"]["tone"])
            for ref in sc["references"]:
                if ref["pierced_by"]:
                    print("  ", ref["label"], ref["status"], [p["graha"] for p in ref["pierced_by"]])


asyncio.run(main())
