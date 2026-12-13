"""
refund_agent.py — UC-1 Refund Request (fixed-step flow)

Steps:
  1. Find order ID in conversation — if missing, ask for it
  2. Look up the order — if not found, ask to verify
  3. Ask for the reason (once)
  4. Assess eligibility:
       Within 14 days + 0 data used  → full refund (auto-approve)
       Within 14 days + partial use  → partial refund (auto-approve)
       Outside 14 days               → escalate to human (never decline)
       Technical failure claim       → escalate to human (never decline)

Customer-facing wording lives in the ../prompts/ prompt file.
"""

import re
import json
from datetime import date, datetime
from langchain_core.messages import AIMessage

from shared.config import ORDERS_FILE
from shared.prompts import PromptLibrary

_prompt = PromptLibrary.for_module(__file__)

_TODAY = date(2026, 12, 6)
_HUMAN_TRIGGERS = ["speak to", "talk to", "human", "real person", "agent please"]
_TECH_KEYWORDS  = ["technical", "fault", "broken", "didn't work", "network", "failed", "not working"]

_DBG = {"agent_name": "Refund Agent", "docs": []}


def _load_orders() -> dict:
    return json.loads(ORDERS_FILE.read_text(encoding="utf-8"))


def _find_order_id(messages: list) -> str | None:
    for msg in reversed(messages):
        match = re.search(r"WH-\d{6}", msg.content, re.IGNORECASE)
        if match:
            return match.group(0).upper()
    return None


def _reason_already_asked(messages: list, order_id: str) -> bool:
    """True once the agent has asked for the refund reason for this order.

    Counting customer turns is not enough: a customer who says "I want a
    refund" and then sends the order ID on its own would skip the question.
    """
    marker = f"Found your order **{order_id}**"
    return any(m.type == "ai" and marker in m.content for m in messages)


def refund_agent(state: dict) -> dict:
    messages  = state["messages"]
    last_msg  = messages[-1].content.lower()

    # Always honour explicit request for a human
    if any(kw in last_msg for kw in _HUMAN_TRIGGERS):
        return {
            "messages":      [AIMessage(content=_prompt("connect_human"))],
            "active_agent":  "",
            "next_agent":    "handoff_agent",
            "handoff_reason": "Customer requested a human agent during the refund flow.",
            "debug_info": {**_DBG, "tools": [], "escalated": True,
                           "escalation_reason": "Customer requested a human agent."},
        }

    # Step 1 — find order ID
    order_id = _find_order_id(messages)
    if not order_id:
        return {
            "messages": [AIMessage(content=_prompt("ask_order_id"))],
            "active_agent": "refund_agent",
            "debug_info": {**_DBG, "tools": [], "escalated": False, "escalation_reason": ""},
        }

    # Step 2 — look up order
    orders = _load_orders()
    order  = orders.get(order_id)
    if not order:
        return {
            "messages": [AIMessage(content=_prompt("order_not_found", order_id=order_id))],
            "active_agent": "refund_agent",
            "debug_info": {**_DBG, "tools": ["fake_orders.json"], "escalated": False,
                           "escalation_reason": ""},
        }

    # Step 3 — ask for reason once
    if not _reason_already_asked(messages, order_id):
        return {
            "messages": [AIMessage(content=_prompt(
                "ask_reason", order_id=order_id,
                plan=order["plan"], purchase_date=order["purchase_date"],
            ))],
            "active_agent": "refund_agent",
            "debug_info": {**_DBG, "tools": ["fake_orders.json"], "escalated": False,
                           "escalation_reason": ""},
        }

    # Step 4 — assess eligibility
    purchase_date = datetime.strptime(order["purchase_date"], "%Y-%m-%d").date()
    days_since    = (_TODAY - purchase_date).days
    used          = order["data_used_gb"]
    total         = order["data_total_gb"]
    price         = order["price_paid"]
    currency      = order["currency"]

    # Technical failure → always escalate
    if any(kw in last_msg for kw in _TECH_KEYWORDS):
        return {
            "messages": [AIMessage(content=_prompt("technical_review", order_id=order_id))],
            "active_agent":   "",
            "next_agent":     "handoff_agent",
            "handoff_reason": (
                f"Technical failure claim — order {order_id}: "
                f"{used}GB of {total}GB used, purchased {days_since} days ago."
            ),
            "debug_info": {**_DBG, "tools": ["fake_orders.json"], "escalated": True,
                           "escalation_reason": f"Technical failure claim on order {order_id}."},
        }

    # Within 14 days, unused → full refund
    if days_since <= 14 and used == 0:
        return {
            "messages": [AIMessage(content=_prompt(
                "full_refund", order_id=order_id, currency=currency,
                price=f"{price:.2f}", days_since=days_since,
            ))],
            "active_agent": "",
            "debug_info": {**_DBG, "tools": ["fake_orders.json"], "escalated": False,
                           "escalation_reason": ""},
        }

    # Within 14 days, partial use → partial refund
    if days_since <= 14 and used > 0:
        unused  = total - used
        refund  = round((unused / total) * price, 2)
        return {
            "messages": [AIMessage(content=_prompt(
                "partial_refund", order_id=order_id, currency=currency,
                refund=f"{refund:.2f}", used=used, total=total, unused=f"{unused:.1f}",
            ))],
            "active_agent": "",
            "debug_info": {**_DBG, "tools": ["fake_orders.json"], "escalated": False,
                           "escalation_reason": ""},
        }

    # Outside 14 days → escalate, never decline
    return {
        "messages": [AIMessage(content=_prompt(
            "outside_window", order_id=order_id, days_since=days_since,
        ))],
        "active_agent":   "",
        "next_agent":     "handoff_agent",
        "handoff_reason": (
            f"Refund outside 14-day window — order {order_id}: "
            f"{used}GB of {total}GB used, purchased {days_since} days ago."
        ),
        "debug_info": {**_DBG, "tools": ["fake_orders.json"], "escalated": True,
                       "escalation_reason": f"Order {order_id} is {days_since} days old (outside 14-day window)."},
    }
