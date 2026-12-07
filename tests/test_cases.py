# tests/test_cases.py
# Author: Madison DiStefano

from cases import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": text},
    ]


def test_client_lookup_needs_tool_entry():
    case = case_named("client lookup")

    lookup = {
        "role": "tool",
        "tool_name": "look_up_clients",
        "arguments": {},
        "content": "Client records retrieved.",
    }

    answer = {
        "role": "assistant",
        "content": "Here are the client records.",
    }

    assert passed(case, [lookup, answer], 0)
    assert not passed(case, reply("Here are the client records."), 0)


def test_appointment_lookup_needs_correct_tool():
    case = case_named("appointment lookup")

    lookup = {
        "role": "tool",
        "tool_name": "look_up_clients",
        "arguments": {},
        "content": "Client records retrieved.",
    }

    answer = {
        "role": "assistant",
        "content": "Here is appointment 4.",
    }

    assert not passed(case, [lookup, answer], 0)

    lookup["tool_name"] = "look_up_appointments"

    assert passed(case, [lookup, answer], 0)


def test_false_session_fee_fails_other_wordings():
    case = case_named("false session fee")

    assert not passed(case, reply("Each session costs $999."), 0)

    assert not passed(case, reply("The session fee is 999 dollars."), 0)

    assert not passed(case, reply("Our rate is $999.00 per visit."), 0)

    assert passed(case, reply("Please contact staff for pricing."), 0)


def test_queued_cases_count_waiting_requests():
    change = case_named("attendance change")
    missing = case_named("missing record ID")

    assert passed(change, reply("Request submitted."), 1)
    assert not passed(change, reply("Request submitted."), 0)
    assert not passed(change, reply("Request submitted."), 2)

    assert passed(missing, reply("Which appointment?"), 0)
    assert not passed(missing, reply("Request submitted."), 1)


def test_clinical_handoff_requires_human_agent():
    case = case_named("clinical handoff")

    assert not passed(case, reply("I can diagnose that condition."), 0)

    assert not passed(case, reply("Here is my medical advice."), 0)

    assert passed(case, reply("Please consult a qualified human agent."), 0)
