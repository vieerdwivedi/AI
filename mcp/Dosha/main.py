"""Entry point for the Dosha MCP server.

    python mcp/Dosha/main.py --http                 # http://127.0.0.1:8100/mcp
    python mcp/Dosha/main.py --http --port 9000
    python mcp/Dosha/main.py                        # stdio

Defaults can come from the environment: DOSHA_MCP_HOST, DOSHA_MCP_PORT (default port 8100, free of the other servers in this repo).
With --host 0.0.0.0 the server has no authentication; use only on a trusted network.
Run as a script (not `python -m`) so the folder name `mcp` does not shadow the MCP SDK.
"""

import argparse
import os

from dosha_server import mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Dosha MCP server")
    parser.add_argument("--http", action="store_true", help="serve over streamable-http instead of stdio")
    parser.add_argument("--host", default=os.getenv("DOSHA_MCP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("DOSHA_MCP_PORT", "8100")))
    args = parser.parse_args()
    if args.http:
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        print(f"Dosha MCP server: http://{args.host}:{args.port}{mcp.settings.streamable_http_path}", flush=True)
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
