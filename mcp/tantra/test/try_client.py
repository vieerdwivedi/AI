"""Smoke test: start the Tantra MCP server over stdio and call tools through a real MCP client.

Run:  python mcp/tantra/test/try_client.py
"""

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = str(Path(__file__).resolve().parent.parent / "main.py")
CALLS = [
    ("tantra_overview", {}),
    ("search_tantra", {"query": "kundalini awakening"}),
    ("get_deity", {"name": "Chinnamasta"}),
    ("get_mantra", {"name": "Navarna"}),
    ("analyze_mantra", {"text": "Om Namah Shivaya"}),
    ("transliterate", {"text": "ॐ गं गणपतये नमः", "source_scheme": "auto", "target_scheme": "hk"}),
    ("purascharana_plan", {"mantra_text": "aiṃ hrīṃ klīṃ cāmuṇḍāyai vicce", "days": 90}),
    ("japa_calculator", {"target_repetitions": 125000, "malas_per_day": 11, "seconds_per_repetition": 3}),
    ("tara_bala", {"person": "Rohini", "mantra_text": "oṃ gaṃ gaṇapataye namaḥ"}),
    ("nitya_for_tithi", {"tithi": 8, "paksha": "shukla"}),
    ("get_varna", {"letter": "kṣa"}),
    ("get_sri_yantra_avarana", {"number": 4}),
    ("find_mantras_for_purpose", {"purpose": "protection from fear"}),
    ("find_mantras_for_purpose", {"purpose": "vashikarana of my enemy"}),
    ("learning_path", {"track": "mantra"}),
    ("get_entry", {"entry_id": "not-a-real-entry"}),
]


async def main() -> int:
    params = StdioServerParameters(command=sys.executable, args=[SERVER])
    bad = 0
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            print("tools:", len(tools))
            res_list = (await session.list_resources()).resources
            tmpl = (await session.list_resource_templates()).resourceTemplates
            prompts = (await session.list_prompts()).prompts
            print("resources:", len(res_list), "templates:", len(tmpl), "prompts:", len(prompts))
            for name, args in CALLS:
                res = await session.call_tool(name, args)
                text = "".join(getattr(c, "text", "") for c in res.content)
                flag = "ERR" if res.isError else "ok "
                print(f"[{flag}] {name} {json.dumps(args, ensure_ascii=False)[:70]} -> {text[:150].replace(chr(10), ' ')}")
                expect_err = name == "get_entry"
                if bool(res.isError) != expect_err:
                    bad += 1
            r = await session.read_resource("tantra://entry/trika")
            print("resource trika:", r.contents[0].text[:80].replace("\n", " "))
    print("FAILED" if bad else "ALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
