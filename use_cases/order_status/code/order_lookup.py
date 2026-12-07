"""
order_lookup.py
LangChain @tool used by the order_status ReAct agent (UC-4).
Claude calls this tool when the customer provides an order ID.
"""

import json
from langchain_core.tools import tool

from shared.config import ORDERS_FILE


def _load_orders() -> dict:
    return json.loads(ORDERS_FILE.read_text(encoding="utf-8"))


@tool
def lookup_order(order_id: str) -> str:
    """
    Look up a Wayhop order by its order ID (format: WH-XXXXXX).
    Returns order status, plan name, purchase date, and eSIM delivery status.
    """
    orders = _load_orders()
    order = orders.get(order_id.upper().strip())

    if not order:
        return (
            f"No order found with ID {order_id}. "
            "Please ask the customer to double-check the order ID in their confirmation email."
        )

    return (
        f"Order {order_id.upper()}:\n"
        f"  Plan: {order['plan']}\n"
        f"  Destination: {order['destination']}\n"
        f"  Purchased: {order['purchase_date']}\n"
        f"  Order status: {order['status']}\n"
        f"  eSIM status: {order['esim_status']}\n"
        f"  Price paid: {order['currency']} {order['price_paid']}"
    )
