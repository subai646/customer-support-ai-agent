"""
order_status_agent.py — UC-4 Order Status Lookup (ReAct agent)

This is the only ReAct agent in the system.
Claude decides when to call the lookup_order tool, reads the result,
and reports the status back to the customer.

Difference from the fixed-step flows:
  - Claude chooses when to call the tool (not a fixed step)
  - If the customer gives an order ID, Claude calls the tool immediately
  - If not, Claude asks for it naturally in conversation

System prompt lives in the ../prompts/ prompt file.
"""

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.prebuilt import create_react_agent

from shared.config import CLAUDE_MODEL
from shared.prompts import PromptLibrary
from .order_lookup import lookup_order

_prompt = PromptLibrary.for_module(__file__)

# Read-only tools only: the agent can look an order up but never change it.
TOOLS = [lookup_order]

_llm        = ChatAnthropic(model=CLAUDE_MODEL)
_react_app  = create_react_agent(_llm, TOOLS)


def order_status_node(state: dict) -> dict:
    # Prepend the system prompt to the messages so Claude knows its role
    messages_with_system = [SystemMessage(content=_prompt("system"))] + list(state["messages"])
    result = _react_app.invoke({"messages": messages_with_system})

    # Collect names of any tools actually called by the ReAct agent
    tools_called = [
        m.name for m in result["messages"]
        if isinstance(m, ToolMessage) and hasattr(m, "name")
    ]

    return {
        "messages":     [result["messages"][-1]],
        "active_agent": "",
        "next_agent":   "",
        "debug_info": {
            "agent_name": "Order Status Agent",
            "docs":       [],
            "tools":      tools_called,
            "escalated":  False,
            "escalation_reason": "",
        },
    }
