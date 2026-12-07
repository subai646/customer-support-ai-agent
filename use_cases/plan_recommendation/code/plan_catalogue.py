"""
plan_catalogue.py
Plain function (not a LangChain tool) used directly by the plan_rec agent (UC-3).
Returns a list of plans for a given destination.
"""

import json

from shared.config import PLANS_FILE

SUPPORTED_DESTINATIONS = ["japan", "europe", "usa", "uk", "australia"]


def get_plans(destination: str) -> list[dict]:
    """Return plans for a destination. Returns empty list if destination not found."""
    data = json.loads(PLANS_FILE.read_text(encoding="utf-8"))
    return data.get(destination.lower().strip(), [])


def format_plans_for_prompt(plans: list[dict]) -> str:
    """Format plan list as readable text for a Claude prompt."""
    lines = []
    for p in plans:
        line = f"- {p['name']}: {p['data']}, {p['days']} days, £{p['price']} ({p['network']}, {p['speed']})"
        lines.append(line)
    return "\n".join(lines)
