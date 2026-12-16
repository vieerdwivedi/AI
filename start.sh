#!/usr/bin/env bash
# Install everything (first run) and start the MCP server.
#   ./start.sh            set up and run
#   ./start.sh --setup    set up only
set -euo pipefail

APP="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)/claude"
cd "$APP"
export PATH="$PATH:$HOME/.local/bin"

say()  { printf '  \033[35m✦\033[0m %s\n' "$*"; }
ok()   { printf '  \033[32m✔\033[0m %s\n' "$*"; }
fail() { printf '  \033[31m✘ %s\033[0m\n' "$*" >&2; exit 1; }

# 1. Python + venv
if ! command -v python3 >/dev/null || ! python3 -c 'import venv, ensurepip' 2>/dev/null; then
  say "Installing Python venv support (needs sudo)"
  sudo apt-get update -qq && sudo apt-get install -y -qq python3 python3-venv
fi
if ! .venv/bin/python -m pip --version >/dev/null 2>&1; then
  say "Creating virtual environment"
  rm -rf .venv && python3 -m venv .venv
fi
ok "Virtual environment"

# 2. Python packages (only when requirements.txt changes)
if ! sha256sum -c .venv/.req.sha256 >/dev/null 2>&1; then
  say "Installing Python packages"
  .venv/bin/python -m pip install -q -r requirements.txt
  sha256sum requirements.txt > .venv/.req.sha256
fi
ok "Python packages"

# 3. cloudflared (user install, no sudo)
if ! command -v cloudflared >/dev/null; then
  case "$(uname -m)" in
    x86_64) arch=amd64 ;;
    aarch64|arm64) arch=arm64 ;;
    *) fail "Unsupported CPU: $(uname -m)" ;;
  esac
  say "Downloading cloudflared"
  mkdir -p "$HOME/.local/bin"
  tmp="$(mktemp)"
  curl -fsSL -o "$tmp" "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$arch"
  install -m 755 "$tmp" "$HOME/.local/bin/cloudflared"
  rm -f "$tmp"
fi
ok "cloudflared"

# 4. First-run configuration (run.py creates the secret and the tunnel)
if [ ! -f .env ]; then
  read -rp "  Folder the MCP may access [$APP]: " root
  read -rp "  Public domain (e.g. mcp.example.com): " domain
  [ -n "$domain" ] || fail "A domain is required."
  (umask 077; printf 'MCP_ROOT=%s\nMCP_DOMAIN=%s\n' "${root:-$APP}" "$domain" > .env)
fi
chmod 600 .env
ok "Configuration"

[ "${1:-}" = "--setup" ] && exit 0
exec .venv/bin/python run.py
