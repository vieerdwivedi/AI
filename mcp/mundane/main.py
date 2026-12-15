"""Entry point for the Mundane Astrology MCP server (Western + Vedic mundane astrology: exact astronomy and a sourced knowledge base).

    python mcp/mundane/main.py --http                     # separate server: http://127.0.0.1:8120/mcp (agents connect here)
    python mcp/mundane/main.py --http --port 9000         # other port
    python mcp/mundane/main.py --http --host 0.0.0.0      # reachable from other machines (no authentication; trusted networks only)
    python mcp/mundane/main.py                            # stdio (for MCP clients that launch the server themselves)

Defaults can also come from the environment: MUNDANE_MCP_HOST, MUNDANE_MCP_PORT.

Run it as a script (not `python -m`), so the folder name `mcp` does not shadow the MCP SDK.
"""

import argparse
import os

from mundane_server import mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Mundane Astrology MCP server")
    parser.add_argument("--http", action="store_true", help="serve over streamable-http (separate server) instead of stdio")
    parser.add_argument("--host", default=os.getenv("MUNDANE_MCP_HOST", "127.0.0.1"), help="bind address (http only)")
    parser.add_argument("--port", type=int, default=int(os.getenv("MUNDANE_MCP_PORT", "8120")), help="port (http only)")
    args = parser.parse_args()

    if args.http:
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        print(f"Mundane MCP server: http://{args.host}:{args.port}{mcp.settings.streamable_http_path}", flush=True)
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
