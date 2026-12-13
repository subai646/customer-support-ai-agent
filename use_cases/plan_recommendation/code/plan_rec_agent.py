"""
plan_rec_agent.py — UC-3 Plan Recommendation (fixed-step profiling flow)

Flow:
  1. Find destination in conversation — if missing, ask
  2. Fetch plans from the catalogue
  3. Ask Claude to recommend 2–3 options based on the conversation context

Prompts live in the ../prompts/ prompt file.
"""

import re

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage

from shared.config import CLAUDE_MODEL
from shared.prompts import PromptLibrary
from .plan_catalogue import get_plans, format_plans_for_prompt, SUPPORTED_DESTINATIONS

_prompt = PromptLibrary.for_module(__file__)

_HUMAN_KW = ["speak to", "talk to", "human", "real person"]
_DBG = {"agent_name": "Plan Recommendation Agent", "docs": [], "tools": ["fake_plans.json"]}


def _find_destination(messages: list) -> str | None:
    """Latest destination the customer named, matched as a whole word
    (so "usage" is not read as "usa")."""
    for msg in reversed(messages):
        if msg.type != "human":
            continue
        text = msg.content.lower()
        for dest in SUPPORTED_DESTINATIONS:
            if re.search(rf"\b{dest}\b", text):
                return dest
    return None


def plan_rec_agent(state: dict) -> dict:
    messages = state["messages"]
    last_msg = messages[-1].content.lower()

    if any(kw in last_msg for kw in _HUMAN_KW):
        return {
            "messages":      [AIMessage(content=_prompt("connect_human"))],
            "active_agent":  "",
            "next_agent":    "handoff_agent",
            "handoff_reason": "Customer requested human during plan recommendation.",
            "debug_info": {**_DBG, "escalated": True,
                           "escalation_reason": "Customer requested a human agent."},
        }

    destination = _find_destination(messages)

    # No destination yet — ask
    if not destination:
        return {
            "messages": [AIMessage(content=_prompt(
                "ask_destination",
                destinations=", ".join(d.title() for d in SUPPORTED_DESTINATIONS),
            ))],
            "active_agent": "plan_rec_agent",
            "debug_info": {**_DBG, "tools": [], "escalated": False, "escalation_reason": ""},
        }

    # Destination found — fetch plans
    plans = get_plans(destination)
    if not plans:
        return {
            "messages": [AIMessage(content=_prompt("no_plans", destination=destination.title()))],
            "active_agent": "",
            "debug_info": {**_DBG, "tools": [], "escalated": False, "escalation_reason": ""},
        }

    # Ask Claude to recommend based on the conversation
    llm = ChatAnthropic(model=CLAUDE_MODEL)
    response = llm.invoke([
        SystemMessage(content=_prompt("system")),
        *messages,
        HumanMessage(content=_prompt(
            "recommend_request",
            destination=destination.title(),
            plans=format_plans_for_prompt(plans),
        )),
    ])

    return {
        "messages":     [AIMessage(content=response.content)],
        "active_agent": "",
        "debug_info": {**_DBG, "escalated": False, "escalation_reason": ""},
    }
