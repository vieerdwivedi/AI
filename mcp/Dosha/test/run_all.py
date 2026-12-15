"""Run the whole Dosha test suite with the current interpreter.  Exit code 0 = all green.

    /workspaces/AI/.venv/bin/python mcp/Dosha/test/run_all.py
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
r = subprocess.run([sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", "-W", "ignore", str(HERE)], cwd=HERE)
print("\nALL GREEN" if r.returncode == 0 else "\nFAILED")
sys.exit(r.returncode)
