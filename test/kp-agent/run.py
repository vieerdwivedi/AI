"""Run the KP agent with the agent-framework:  python test/kp-agent/run.py [framework options]   (default config: this project's)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRAMEWORK = HERE.parents[1] / "agent-framework"
sys.path.insert(0, str(FRAMEWORK))

from cli import main  # noqa: E402

if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--config" not in argv:
        argv = ["--config", str(HERE / "agents" / "configfile.config"), *argv]
    raise SystemExit(main(argv))
