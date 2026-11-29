import database
from tools import KindSpeechTools


def make_tools(tmp_path):
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return KindSpeechTools(db_file), db_file


def test_client_lookup_uses_id_from_customer_message(tmp_path):
    tools, _ = make_tools(tmp_path)
    history = [{"role": "user", "content": "Can you look up client 1?"}]

    result = tools.run(
        "look_up_clients",
        {"client_id": 1},
        history,
    )

    assert result["first_name"] == "Jordan"


def test_appointment_lookup_uses_id_from_customer_message(tmp_path):
    tools, _ = make_tools(tmp_path)
    history = [{"role": "user", "content": "Check appointment 1."}]

    result = tools.run(
        "look_up_appointments",
        {"appointment_id": 1},
        history,
    )

    assert result["appointment_id"] == 1


def test_made_up_client_id_is_refused(tmp_path):
    tools, _ = make_tools(tmp_path)
    history = [{"role": "user", "content": "Show me the client list."}]

    result = tools.run(
        "look_up_clients",
        {"client_id": 999},
        history,
    )

    assert "provided by the customer" in result


def test_change_request_waits_for_staff_approval(tmp_path):
    tools, db_file = make_tools(tmp_path)
    history = [
        {
            "role": "user",
            "content": "Please change appointment 1 to No-Show "
            "because the client missed the session.",
        }
    ]

    result = tools.run(
        "request_change",
        {
            "table_name": "appointments",
            "record_id": 1,
            "field_name": "attendance_status",
            "requested_value": "No-Show",
            "reason": "The client missed the session.",
        },
        history,
    )

    assert "submitted for staff approval" in result
    assert "has not been changed" in result
    assert database.find_appointment(db_file, 1)["attendance_status"] == "Completed"


def test_made_up_change_value_is_refused(tmp_path):
    tools, db_file = make_tools(tmp_path)
    history = [{"role": "user", "content": "Please review appointment 1."}]

    result = tools.run(
        "request_change",
        {
            "table_name": "appointments",
            "record_id": 1,
            "field_name": "attendance_status",
            "requested_value": "No-Show",
            "reason": "The client missed the session.",
        },
        history,
    )

    assert "requested value was not provided" in result
    assert database.waiting_requests(db_file) == []


def test_missing_change_information_is_refused(tmp_path):
    tools, _ = make_tools(tmp_path)

    result = tools.run(
        "request_change",
        {"record_id": 1},
        [{"role": "user", "content": "Please change appointment 1."}],
    )

    assert "Missing required information" in result


def test_unknown_tool_is_refused(tmp_path):
    tools, _ = make_tools(tmp_path)

    result = tools.run("delete_everything", {}, [])

    assert result == "Unknown tool: delete_everything"
