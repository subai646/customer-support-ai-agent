"""
handoff_agent.py — UC-5 Human Handoff

Triggered by:
  - Customer explicitly asking for a human
  - Refund outside policy window (never auto-decline)
  - Technical failure claim
  - Troubleshooting exhausted all 3 steps

What it does:
  1. Uses Claude to generate a 3–5 line handoff summary
  2. Logs the reason + summary to the console (simulates ticket creation)
  3. Tells the customer what has been shared with the human agent

Prompts live in the ../prompts/ prompt file.
"""

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage

from shared.config import CLAUDE_MODEL
from shared.prompts import PromptLibrary

_prompt = PromptLibrary.for_module(__file__)


def handoff_agent(state: dict) -> dict:
    messages        = state["messages"]
    handoff_reason  = state.get("handoff_reason") or "Not specified"

    # Build a plain-text transcript for the summary prompt
    transcript = "\n".join(
        f"{'Customer' if m.type == 'human' else 'Agent'}: {m.content}"
        for m in messages
        if hasattr(m, "type") and m.type in ("human", "ai")
    )

    # Generate a handoff brief using Claude
    llm = ChatAnthropic(model=CLAUDE_MODEL)
    summary_response = llm.invoke([
        SystemMessage(content=_prompt("system")),
        HumanMessage(content=_prompt(
            "brief_request", reason=handoff_reason, transcript=transcript,
        )),
    ])
    summary = summary_response.content

    # Log to console (in production: create a CRM ticket)
    print("\n" + "=" * 60)
    print("  [HANDOFF TO HUMAN AGENT]")
    print("=" * 60)
    print(f"Reason:  {handoff_reason}")
    print(f"\nHandoff brief:\n{summary}")
    print("=" * 60 + "\n")

    return {
        "messages": [AIMessage(content=_prompt("customer_message", summary=summary))],
        "active_agent":    "",
        "next_agent":      "",
        "handoff_summary": summary,
        "debug_info": {
            "agent_name": "Human Handoff Agent",
            "docs":       [],
            "tools":      [],
            "escalated":  True,
            "escalation_reason": handoff_reason,
        },
    }
