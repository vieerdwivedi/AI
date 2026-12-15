"""Run the whole Matching test suite with the current interpreter.  Exit code 0 = all green.

    /workspaces/AI/.venv/bin/python mcp/Matching/test/run_all.py
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
r = subprocess.run([sys.executable, "-m", "pytest", str(HERE), "-q", "-p", "no:cacheprovider"], cwd=HERE.parent)
print("\nALL GREEN" if r.returncode == 0 else "\nFAILED")
sys.exit(r.returncode)
