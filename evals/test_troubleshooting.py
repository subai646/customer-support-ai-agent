"""UC-2 eSIM troubleshooting: one step at a time, hand off after 3 failed steps."""

import pytest

from conftest import run_turns, reply
from use_cases.troubleshooting.code.troubleshoot_agent import troubleshoot_agent


def test_starts_by_asking_about_the_device():
    [r] = run_turns(troubleshoot_agent, ["My eSIM won't connect"])
    assert r["agent_data"] == {"troubleshoot_step": 1}


def test_walks_steps_in_order():
    results = run_turns(troubleshoot_agent, [
        "My eSIM won't connect", "iPhone 15, no signal", "Done, still nothing", "Still not working",
    ])
    assert "Step 1" in reply(results[1])
    assert "Step 2" in reply(results[2])
    assert "Step 3" in reply(results[3])


def test_hands_off_after_three_failed_steps_with_summary():
    *_, r = run_turns(troubleshoot_agent, [
        "My eSIM won't connect", "Pixel 8", "no luck", "nope", "still nothing",
    ])
    assert r["next_agent"] == "handoff_agent"
    assert "Step 1" in r["handoff_reason"] and "Step 3" in r["handoff_reason"]


@pytest.mark.parametrize("negative", [
    "Still not working",
    "It's not working",
    "doesn't work",
    "No, same problem",
    "Still disconnected",
])
def test_negative_reply_is_not_read_as_resolved(negative):
    # Regression: "not working" contains "working" and used to close the case.
    results = run_turns(troubleshoot_agent, ["My eSIM won't connect", "iPhone 13", negative])
    assert "Step 2" in reply(results[-1])


@pytest.mark.parametrize("positive", ["It works now, thanks!", "Connected!", "Fixed, perfect"])
def test_positive_reply_closes_the_case(positive):
    results = run_turns(troubleshoot_agent, ["My eSIM won't connect", "iPhone 13", positive])
    assert results[-1]["active_agent"] == ""
    assert results[-1].get("next_agent") in (None, "")


def test_customer_can_ask_for_human_mid_flow():
    *_, r = run_turns(troubleshoot_agent, ["My eSIM won't connect", "iPhone", "I want to speak to a human"])
    assert r["next_agent"] == "handoff_agent"
