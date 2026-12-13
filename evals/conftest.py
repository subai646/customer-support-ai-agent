"""Shared helpers for the evaluation suite.

The fixed-step flows (refund, troubleshooting, plan profiling) and the
order-lookup tool make their decisions in code, so they can be tested
without an API key. Each test is one scenario a support team would care
about, written as a short conversation.
"""

import os
import sys
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Some modules create a Claude client when imported. These tests never call
# the model, so a placeholder key is enough to import them.
os.environ.setdefault("ANTHROPIC_API_KEY", "not-used-by-these-tests")


def chat(*turns: str) -> list:
    """Build a conversation. Turns alternate customer, agent, customer, ...

    chat("I want a refund", "Could you share your order ID?", "WH-100001")
    """
    return [HumanMessage(content=t) if i % 2 == 0 else AIMessage(content=t)
            for i, t in enumerate(turns)]


def run_turns(agent, customer_turns: list[str], state: dict | None = None) -> list[dict]:
    """Play a multi-turn conversation through one agent, carrying state the
    way the LangGraph checkpointer does. Returns the agent's result per turn."""
    state = dict(state or {})
    state.setdefault("messages", [])
    results = []
    for text in customer_turns:
        state["messages"] = state["messages"] + [HumanMessage(content=text)]
        result = agent(state)
        state["messages"] = state["messages"] + result.get("messages", [])
        if "agent_data" in result:
            state["agent_data"] = result["agent_data"]
        results.append(result)
    return results


def reply(result: dict) -> str:
    return result["messages"][-1].content
