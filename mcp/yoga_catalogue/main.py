"""Entry point for the Yoga Catalogue MCP server.

    python mcp/yoga_catalogue/main.py --http                 # separate server: http://127.0.0.1:8090/mcp (agents connect here)
    python mcp/yoga_catalogue/main.py --http --port 9090     # other port
    python mcp/yoga_catalogue/main.py --http --host 0.0.0.0  # reachable from other machines (no authentication: trusted networks only)
    python mcp/yoga_catalogue/main.py                        # stdio (for MCP clients that launch the server themselves)

Defaults can also come from the environment: YOGA_MCP_HOST, YOGA_MCP_PORT.

Run it as a script (not `python -m`), so the folder name `mcp` does not shadow the MCP SDK.
"""

import argparse
import os
import sys
from pathlib import Path

# make sibling modules importable regardless of the working directory
sys.path.insert(0, str(Path(__file__).resolve().parent))

from yoga_server import mcp  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Yoga Catalogue MCP server (offline poses, sequences and practice builder)")
    parser.add_argument("--http", action="store_true", help="serve over streamable-http instead of stdio")
    parser.add_argument("--host", default=os.getenv("YOGA_MCP_HOST", "127.0.0.1"), help="bind address (http only)")
    parser.add_argument("--port", type=int, default=int(os.getenv("YOGA_MCP_PORT", "8090")), help="port (http only)")
    args = parser.parse_args()

    if args.http:
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        print(f"Yoga Catalogue MCP server: http://{args.host}:{args.port}{mcp.settings.streamable_http_path}", flush=True)
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
