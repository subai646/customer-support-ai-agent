"""UC-3 plan profiling and UC-4 order lookup tool (the parts decided in code)."""

import pytest

from conftest import chat, run_turns, reply
from use_cases.order_status.code.order_lookup import lookup_order
from use_cases.plan_recommendation.code.plan_catalogue import get_plans
from use_cases.plan_recommendation.code.plan_rec_agent import _find_destination, plan_rec_agent


# --- UC-3 Plan recommendation -------------------------------------------------

@pytest.mark.parametrize("message, expected", [
    ("Going to Japan for two weeks", "japan"),
    ("Travelling around Europe in March", "europe"),
    ("Need data for the USA", "usa"),
    ("Visiting the UK", "uk"),
    ("Australia trip, lots of maps", "australia"),
])
def test_finds_destination(message, expected):
    assert _find_destination(chat(message)) == expected


def test_usage_is_not_read_as_usa():
    # Regression: substring matching read "usage" as "usa".
    assert _find_destination(chat("I have heavy data usage, which plan?")) is None


def test_ignores_destinations_listed_by_the_agent():
    # Regression: the agent's own list of destinations used to be matched.
    msgs = chat("Which plan should I buy?",
                "Where are you travelling? We cover Japan, Europe, USA, UK, Australia.",
                "Not sure yet")
    assert _find_destination(msgs) is None


def test_asks_for_destination_when_missing():
    [r] = run_turns(plan_rec_agent, ["Which plan should I buy?"])
    assert r["active_agent"] == "plan_rec_agent"


def test_catalogue_has_plans_for_every_supported_destination():
    for dest in ["japan", "europe", "usa", "uk", "australia"]:
        assert len(get_plans(dest)) >= 3


def test_catalogue_names_no_real_networks():
    for dest in ["japan", "europe", "usa", "uk", "australia"]:
        for plan in get_plans(dest):
            assert plan["network"] in ("Local partner network", "Multiple carriers")


# --- UC-4 Order status tool -----------------------------------------------------

def test_lookup_known_order():
    out = lookup_order.invoke({"order_id": "WH-100005"})
    assert "processing" in out and "Australia" in out


def test_lookup_is_case_and_space_tolerant():
    assert "Japan" in lookup_order.invoke({"order_id": "  wh-100001 "})


def test_lookup_unknown_order_asks_customer_to_check():
    assert "No order found" in lookup_order.invoke({"order_id": "WH-000000"})


def test_order_tool_is_read_only():
    # The ReAct agent gets only read tools, so it cannot change an order.
    from use_cases.order_status.code import order_status_agent
    assert [t.name for t in order_status_agent.TOOLS] == ["lookup_order"]
