# Refund Agent — Prompts (UC-1)

Customer-facing messages for `code/refund_agent.py`. The refund **decision** (full, partial or escalate) is made in code, never by the model. These are only the words the customer sees.

Each `## section` below is one prompt, looked up by the name before the dash. `{placeholders}` are filled in by the code.

## connect_human — Customer asks for a human at any point

Of course, connecting you to a human agent right away.

## ask_order_id — Step 1: no order ID in the conversation yet

I'd be happy to help with a refund. Could you share your order ID? It looks like **WH-100001** — you'll find it in your purchase confirmation email.

## order_not_found — Step 2: order ID not in the order system

I couldn't find an order with ID **{order_id}**. Could you double-check it in your confirmation email?

## ask_reason — Step 3: order found, ask why (asked once)

Found your order **{order_id}**: *{plan}* purchased on {purchase_date}.

Could you briefly tell me why you'd like a refund? (e.g. unused, technical issue, wrong plan)

## full_refund — Decision: within 14 days, no data used

Your order **{order_id}** qualifies for a **full refund of {currency} {price}**.

Purchased {days_since} days ago with no data used. The refund will be returned to your original payment method within 5 business days.

## partial_refund — Decision: within 14 days, some data used (pro-rata)

Your order **{order_id}** qualifies for a **partial refund of {currency} {refund}**.

- Data used: {used} GB of {total} GB
- Refund: pro-rata for unused {unused} GB

The refund will be returned to your original payment method within 5 business days.

## technical_review — Decision: technical-failure claim → human review

Thank you. Order **{order_id}** has been flagged for a **technical failure review**.

We never make automatic decisions on technical claims — a human agent will review your case and respond within 24 hours.

## outside_window — Decision: outside 14 days → human review, never decline

Your order **{order_id}** was purchased **{days_since} days ago**, which is outside our standard 14-day window.

However, we never automatically refuse a request — I'm escalating this to our team for manual review. A human agent will assess your case and respond within 24 hours.
