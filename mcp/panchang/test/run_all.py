"""Run the whole Panchang test suite and print a per-file summary.

    /workspaces/AI/.venv/bin/python mcp/panchang/test/run_all.py            # everything
    /workspaces/AI/.venv/bin/python mcp/panchang/test/run_all.py -f 04 07   # only files whose name contains 04 or 07
    /workspaces/AI/.venv/bin/python mcp/panchang/test/run_all.py --fast     # skip the slow files (protocol, sweeps)

Exit code is 0 only if every test passes.
"""

import argparse
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-f", "--files", nargs="*", help="substrings of test file names to run")
    ap.add_argument("--fast", action="store_true", help="skip test_11 (subprocess protocol) and test_12 (sweeps)")
    ap.add_argument("-q", "--quiet", action="store_true")
    args = ap.parse_args()

    files = sorted(HERE.glob("test_*.py"))
    if args.files:
        files = [f for f in files if any(s in f.name for s in args.files)]
    if args.fast:
        files = [f for f in files if not any(s in f.name for s in ("test_11", "test_12"))]

    total = {"run": 0, "fail": 0, "err": 0, "skip": 0}
    rows = []
    for f in files:
        suite = unittest.defaultTestLoader.loadTestsFromName(f.stem)
        t = time.time()
        res = unittest.TextTestRunner(verbosity=0 if args.quiet else 1, stream=sys.stderr if args.quiet else sys.stdout).run(suite)
        dt = time.time() - t
        rows.append((f.name, res.testsRun, len(res.failures), len(res.errors), len(res.skipped), dt))
        total["run"] += res.testsRun
        total["fail"] += len(res.failures)
        total["err"] += len(res.errors)
        total["skip"] += len(res.skipped)

    print("\n" + "=" * 78)
    print(f"{'file':38s}{'tests':>7s}{'fail':>6s}{'err':>5s}{'skip':>6s}{'sec':>8s}")
    for name, n, fl, er, sk, dt in rows:
        print(f"{name:38s}{n:7d}{fl:6d}{er:5d}{sk:6d}{dt:8.1f}")
    print("-" * 78)
    print(f"{'TOTAL':38s}{total['run']:7d}{total['fail']:6d}{total['err']:5d}{total['skip']:6d}")
    ok = total["fail"] == 0 and total["err"] == 0
    print("RESULT:", "ALL PASSED" if ok else "FAILURES")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
