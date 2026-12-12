"""Entry point for the Sarvatobhadra Chakra MCP server.

    python mcp/Sarvatobhadra/main.py --http              # http://127.0.0.1:8080/mcp
    python mcp/Sarvatobhadra/main.py --http --port 9080
    python mcp/Sarvatobhadra/main.py                     # stdio

Defaults can come from SARVATOBHADRA_MCP_HOST / SARVATOBHADRA_MCP_PORT. With --host 0.0.0.0 there is no authentication: trusted networks only.
Run as a script (not `python -m`) so the folder name `mcp` does not shadow the MCP SDK.
"""

import argparse
import os

from sbc_server import mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Sarvatobhadra Chakra MCP server (81-cell transit/muhurta vedha chakra)")
    parser.add_argument("--http", action="store_true", help="serve over streamable-http instead of stdio")
    parser.add_argument("--host", default=os.getenv("SARVATOBHADRA_MCP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("SARVATOBHADRA_MCP_PORT", "8080")))
    args = parser.parse_args()
    if args.http:
        mcp.settings.host = args.host
        mcp.settings.port = args.port
        print(f"Sarvatobhadra MCP server: http://{args.host}:{args.port}{mcp.settings.streamable_http_path}", flush=True)
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
