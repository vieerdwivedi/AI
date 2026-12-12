"""Entry point for the Vastu (Vastu Shastra x Jyotish: astrology of a person) MCP server.

    python mcp/vastu/main.py                       # stdio (MCP clients that launch the server themselves)
    python mcp/vastu/main.py --http                # separate server: http://127.0.0.1:8080/mcp
    python mcp/vastu/main.py --http --port 9080    # other port
    python mcp/vastu/main.py --http --host 0.0.0.0 # reachable from other machines (no authentication: trusted networks only)

Defaults can also come from the environment: VASTU_MCP_HOST, VASTU_MCP_PORT.
Run it as a script (not `python -m`), so the folder name `mcp` does not shadow the MCP SDK.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from vastu_server import mcp  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Vastu MCP server: Vastu Shastra x Jyotish, Swiss Ephemeris + classical rule tables")
    parser.add_argument("--http", action="store_true", help="serve over streamable-http instead of stdio")
    parser.add_argument("--host", default=os.getenv("VASTU_MCP_HOST", "127.0.0.1"), help="bind address (http only)")
    parser.add_argument("--port", type=int, default=int(os.getenv("VASTU_MCP_PORT", "8080")), help="port (http only)")
    args = parser.parse_args()

    if args.http:
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        print(f"Vastu MCP server: http://{args.host}:{args.port}{mcp.settings.streamable_http_path}", flush=True)
        mcp.run(transport="streamable-http")
    else:
        mcp.run()


if __name__ == "__main__":
    main()
