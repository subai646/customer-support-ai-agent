"""Release gate for the support agent.

Runs the evaluation suite and prints a pass rate per flow. Rules decided in
code (refund decisions, escalation, read-only tools) must pass 100%: a single
failure blocks the release.

    python evals/scorecard.py
"""

import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FLOW_BY_TEST = {
    "test_refund": "Refund (UC-1)",
    "test_troubleshooting": "eSIM troubleshooting (UC-2)",
}


def flow_of(classname: str, name: str) -> str:
    module = classname.split(".")[-1]
    if module in FLOW_BY_TEST:
        return FLOW_BY_TEST[module]
    if "lookup" in name or "order" in name:
        return "Order status (UC-4)"
    return "Plan recommendation (UC-3)"


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "report.xml"
        subprocess.run(
            [sys.executable, "-m", "pytest", "evals", "-q", "-p", "no:warnings",
             f"--junitxml={report}"],
            cwd=ROOT, capture_output=True, text=True,
        )
        cases = ET.parse(report).getroot().iter("testcase")
        totals, passed = defaultdict(int), defaultdict(int)
        for case in cases:
            flow = flow_of(case.get("classname", ""), case.get("name", ""))
            totals[flow] += 1
            failed = case.find("failure") is not None or case.find("error") is not None
            passed[flow] += 0 if failed else 1

    print(f"{'Flow':32} {'Tests':>5} {'Passed':>7}  Gate")
    ok = True
    for flow in sorted(totals):
        rate = passed[flow] / totals[flow]
        gate = "PASS" if rate == 1 else "BLOCKED"
        ok &= rate == 1
        print(f"{flow:32} {totals[flow]:>5} {rate:>7.0%}  {gate}")
    print("\nRelease:", "ready to ship" if ok else "blocked, fix failing scenarios first")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
