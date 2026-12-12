"""Entry point for the Lal Kitab MCP server.

    python mcp/lalkitab/main.py --http                    # separate server: http://127.0.0.1:8080/mcp (agents connect here)
    python mcp/lalkitab/main.py --http --port 9080        # other port
    python mcp/lalkitab/main.py --http --host 0.0.0.0     # reachable from other machines (no authentication; trusted networks only)
    python mcp/lalkitab/main.py                           # stdio (for MCP clients that launch the server themselves)

Defaults can also come from the environment: LALKITAB_MCP_HOST, LALKITAB_MCP_PORT.
Run it as a script (not `python -m`), so the folder name `mcp` does not shadow the MCP SDK.
"""

import argparse
import os

from lk_server import mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Lal Kitab MCP server: fixed-sign houses, debts, masnui planets, 35-year cycle, Swiss Ephemeris charts")
    parser.add_argument("--http", action="store_true", help="serve over streamable-http (separate server) instead of stdio")
    parser.add_argument("--host", default=os.getenv("LALKITAB_MCP_HOST", "127.0.0.1"), help="bind address (http only)")
    parser.add_argument("--port", type=int, default=int(os.getenv("LALKITAB_MCP_PORT", "8080")), help="port (http only)")
    args = parser.parse_args()

    if args.http:
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        print(f"Lal Kitab MCP server: http://{args.host}:{args.port}{mcp.settings.streamable_http_path}", flush=True)
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
