"""Entry point for the Matching MCP server.

    python mcp/Matching/main.py --http                 # http://127.0.0.1:8080/mcp
    python mcp/Matching/main.py --http --port 9000
    python mcp/Matching/main.py                        # stdio

Defaults can come from the environment: MATCHING_MCP_HOST, MATCHING_MCP_PORT (default port 8080).
With --host 0.0.0.0 the server has no authentication; use only on a trusted network.
Run as a script (not `python -m`) so the folder name `mcp` does not shadow the MCP SDK.
"""

import argparse
import os

from mt_server import mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Matching (Kundli Milan) MCP server")
    parser.add_argument("--http", action="store_true", help="serve over streamable-http instead of stdio")
    parser.add_argument("--host", default=os.getenv("MATCHING_MCP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("MATCHING_MCP_PORT", "8080")))
    args = parser.parse_args()
    if args.http:
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        print(f"Matching MCP server: http://{args.host}:{args.port}{mcp.settings.streamable_http_path}", flush=True)
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
