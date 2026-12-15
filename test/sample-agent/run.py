"""Run the Atlas sample agent through the framework's own CLI.

    python test/sample-agent/run.py                          # interactive chat (type /help for commands)
    python test/sample-agent/run.py --once "list the files"  # one question, answer on stdout
    python test/sample-agent/run.py --monitor                # + live dashboard at http://127.0.0.1:8765/
    python test/sample-agent/run.py --session work           # save/resume this conversation

Every framework flag works here (--quiet, --metrics-out, --prompt, ...); see --help.
Settings live in agents/configfile.config next to this file. To find the framework this script looks in
/workspaces/AI/agent-framework, or in the folder named by the AGENTFW_HOME environment variable.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAMEWORK = Path(os.environ.get("AGENTFW_HOME") or HERE.parents[1] / "agent-framework")
if not (FRAMEWORK / "cli.py").is_file():
    sys.exit(f"Cannot find the agent framework at {FRAMEWORK}.\n"
             "Set the AGENTFW_HOME environment variable to the agent-framework folder (the one containing cli.py).")
sys.path.insert(0, str(FRAMEWORK))

from cli import main  # noqa: E402  (the framework's CLI)

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--config" not in args:  # default to this agent's config
        args = ["--config", str(HERE / "agents" / "configfile.config"), *args]
    raise SystemExit(main(args))
