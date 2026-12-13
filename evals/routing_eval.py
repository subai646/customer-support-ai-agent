"""Routing evaluation: does the supervisor send each message to the right flow?

This one calls Claude, so it needs ANTHROPIC_API_KEY in .env. It runs each
labelled message in routing_cases.jsonl through the supervisor and reports
accuracy per flow. Release gate: 90% overall and no flow below 80%.

    python evals/routing_eval.py
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

OVERALL_GATE = 0.90
PER_FLOW_GATE = 0.80


def load_cases() -> list[dict]:
    lines = (Path(__file__).parent / "routing_cases.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def evaluate(route) -> int:
    """route(message) -> agent name. Returns a process exit code."""
    totals, correct, misses = defaultdict(int), defaultdict(int), []
    for case in load_cases():
        got = route(case["message"])
        totals[case["expected"]] += 1
        if got == case["expected"]:
            correct[case["expected"]] += 1
        else:
            misses.append((case["message"], case["expected"], got))

    print(f"{'Flow':22} {'Cases':>5} {'Correct':>8}")
    for flow in sorted(totals):
        print(f"{flow:22} {totals[flow]:>5} {correct[flow] / totals[flow]:>8.0%}")
    overall = sum(correct.values()) / sum(totals.values())
    print(f"\nOverall routing accuracy: {overall:.0%}")
    for message, expected, got in misses:
        print(f"  MISS  {message!r}: expected {expected}, got {got}")

    ok = overall >= OVERALL_GATE and all(correct[f] / totals[f] >= PER_FLOW_GATE for f in totals)
    print("\nRelease:", "routing gate passed" if ok else "routing gate BLOCKED")
    return 0 if ok else 1


def route_with_supervisor(message: str) -> str:
    from langchain_core.messages import HumanMessage
    from shared.graph.graph import supervisor
    return supervisor({"messages": [HumanMessage(content=message)]})["next_agent"]


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
    sys.exit(evaluate(route_with_supervisor))
