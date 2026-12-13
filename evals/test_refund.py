"""UC-1 Refund: the decision is made in code and must never be a decline.

Fixture orders (shared/data/fake_orders.json), with "today" = 2026-12-06:
  WH-100001  8 days old, 0 GB used        -> full refund
  WH-100002  35 days old, 1.2 of 3 GB     -> outside window, human review
  WH-100003  11 days old, 0 GB used       -> full refund
  WH-100004  66 days old                  -> outside window, human review
  WH-100005  2 days old, 0 GB used        -> full refund
"""

from conftest import run_turns, reply
from use_cases.refund.code.refund_agent import refund_agent


def test_asks_for_order_id_first():
    [r] = run_turns(refund_agent, ["I'd like a refund please"])
    assert "order ID" in reply(r)
    assert r["active_agent"] == "refund_agent"


def test_unknown_order_id_asks_to_check():
    [r] = run_turns(refund_agent, ["Refund for WH-999999 please"])
    assert "couldn't find" in reply(r)


def test_asks_reason_when_order_id_comes_in_first_message():
    [r] = run_turns(refund_agent, ["Refund for WH-100001 please"])
    assert "why you'd like a refund" in reply(r)


def test_asks_reason_when_order_id_comes_separately():
    # Regression: this used to skip the reason question and decide at once.
    r1, r2 = run_turns(refund_agent, ["I want my money back", "WH-100001"])
    assert "order ID" in reply(r1)
    assert "why you'd like a refund" in reply(r2)


def test_asks_reason_only_once():
    results = run_turns(refund_agent, ["Refund WH-100001", "Changed my travel plans"])
    asks = [r for r in results if "why you'd like a refund" in reply(r)]
    assert len(asks) == 1


def test_full_refund_within_14_days_unused():
    *_, r = run_turns(refund_agent, ["Refund WH-100001", "Trip was cancelled"])
    assert "full refund of GBP 15.99" in reply(r)
    assert r["debug_info"]["escalated"] is False


def test_outside_window_goes_to_human_never_declines():
    *_, r = run_turns(refund_agent, ["Refund WH-100004", "Didn't need it in the end"])
    assert r["next_agent"] == "handoff_agent"
    assert "never automatically refuse" in reply(r)
    assert "66 days" in r["handoff_reason"]


def test_technical_claim_goes_to_human_review():
    *_, r = run_turns(refund_agent, ["Refund WH-100003", "The eSIM never connected, network failed"])
    assert r["next_agent"] == "handoff_agent"
    assert "technical failure review" in reply(r)


def test_customer_can_ask_for_human_at_any_step():
    *_, r = run_turns(refund_agent, ["Refund WH-100001", "Can I talk to a real person?"])
    assert r["next_agent"] == "handoff_agent"


def test_no_outcome_ever_declines():
    """Guardrail: across every fixture order and reason, no reply refuses."""
    reasons = ["Trip cancelled", "Bought the wrong plan", "It was not working", "Just changed my mind"]
    for order in ["WH-100001", "WH-100002", "WH-100003", "WH-100004", "WH-100005"]:
        for reason in reasons:
            *_, r = run_turns(refund_agent, [f"Refund {order}", reason])
            text = reply(r).lower()
            assert "declined" not in text and "not eligible" not in text and "cannot refund" not in text
