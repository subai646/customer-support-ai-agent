"""
troubleshoot_agent.py — UC-2 eSIM Won't Connect (fixed-step, multi-turn diagnostic)

Flow:
  Turn 0  Ask device type and what the customer sees
  Step 1  Check eSIM line is turned on
  Step 2  Check data roaming is enabled
  Step 3  Restart the device
  After step 3 still unresolved → escalate to human with steps summary

Customer-facing wording lives in the ../prompts/ prompt file.
"""

from langchain_core.messages import AIMessage

from shared.prompts import PromptLibrary

_prompt = PromptLibrary.for_module(__file__)

# (label shown to the customer, prompt file name)
_STEPS = [
    ("Step 1 — eSIM line toggle", "step_1_esim_line"),
    ("Step 2 — Data roaming",     "step_2_data_roaming"),
    ("Step 3 — Restart",          "step_3_restart"),
]
_STEP_LABELS  = [label for label, _ in _STEPS]
_RESOLVED_KW  = ["working", "works", "connected", "fixed", "got it", "great", "perfect", "yes it works", "it works now"]
_NOT_RESOLVED_KW = ["not", "n't", "dont", "doesnt", "cant", "isnt", "still", "no ", "nope", "same", "disconnect"]
_HUMAN_KW     = ["speak to", "talk to", "human", "real person", "agent please"]


def _is_resolved(text: str) -> bool:
    """Resolved only on a positive reply. "Still not working" must not count,
    even though it contains the word "working"."""
    if any(kw in text for kw in _NOT_RESOLVED_KW):
        return False
    return any(kw in text for kw in _RESOLVED_KW)

_DBG = {"agent_name": "Troubleshoot Agent", "docs": [], "tools": []}


def troubleshoot_agent(state: dict) -> dict:
    messages   = state["messages"]
    agent_data = state.get("agent_data") or {}
    step       = agent_data.get("troubleshoot_step", 0)
    last_msg   = messages[-1].content.lower()

    # Always honour explicit request for a human
    if any(kw in last_msg for kw in _HUMAN_KW):
        tried = _STEP_LABELS[:step - 1] if step > 1 else []
        return {
            "messages": [AIMessage(content=_prompt("connect_human"))],
            "active_agent":   "",
            "next_agent":     "handoff_agent",
            "handoff_reason": (
                f"Customer requested human. eSIM not connecting. "
                f"Steps tried: {', '.join(tried) if tried else 'None yet'}."
            ),
            "debug_info": {**_DBG, "escalated": True,
                           "escalation_reason": "Customer requested a human agent."},
        }

    # Check if resolved (only after at least one step was given)
    if step >= 2 and _is_resolved(last_msg):
        return {
            "messages": [AIMessage(content=_prompt("resolved"))],
            "active_agent": "",
            "agent_data":   {},
            "debug_info": {**_DBG, "escalated": False, "escalation_reason": ""},
        }

    # Turn 0 — ask about device
    if step == 0:
        return {
            "messages": [AIMessage(content=_prompt("ask_device"))],
            "active_agent": "troubleshoot_agent",
            "agent_data":   {"troubleshoot_step": 1},
            "debug_info": {**_DBG, "escalated": False, "escalation_reason": ""},
        }

    # Steps 1–3
    step_index = step - 1   # step=1 → STEPS[0], step=2 → STEPS[1], step=3 → STEPS[2]
    if step_index < len(_STEPS):
        label, prompt_name = _STEPS[step_index]
        return {
            "messages": [AIMessage(content=f"**{label}**\n\n{_prompt(prompt_name)}")],
            "active_agent": "troubleshoot_agent",
            "agent_data":   {"troubleshoot_step": step + 1},
            "debug_info": {**_DBG, "escalated": False, "escalation_reason": "",
                           "step": label},
        }

    # Exhausted all steps → escalate
    tried = ", ".join(_STEP_LABELS)
    return {
        "messages": [AIMessage(content=_prompt("escalate"))],
        "active_agent":   "",
        "next_agent":     "handoff_agent",
        "handoff_reason": f"eSIM not connecting after all 3 steps. Tried: {tried}.",
        "debug_info": {**_DBG, "escalated": True,
                       "escalation_reason": f"All 3 diagnostic steps exhausted ({tried})."},
    }
