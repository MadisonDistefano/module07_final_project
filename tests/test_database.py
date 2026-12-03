import pytest

import database


def make_db(tmp_path):
    """Create a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return db_file


def test_create_tables_twice_adds_no_duplicate_rows(tmp_path):
    db_file = make_db(tmp_path)

    database.create_tables(db_file)

    assert len(database.all_clients(db_file)) == 5
    assert len(database.all_appointments(db_file)) == 5


def test_find_client_needs_the_exact_id(tmp_path):
    db_file = make_db(tmp_path)

    client = database.find_client(db_file, 1)

    assert client["first_name"] == "Jordan"
    assert database.find_client(db_file, 999) is None


def test_sql_in_a_client_id_is_just_text(tmp_path):
    db_file = make_db(tmp_path)

    result = database.find_client(db_file, "1 OR 1=1")

    assert result is None


def test_change_requests_get_numbers_and_wait(tmp_path):
    db_file = make_db(tmp_path)

    request_id = database.add_change_request(
        db_file,
        "appointments",
        1,
        "attendance_status",
        "No-Show",
        "Correct attendance record",
    )

    requests = database.waiting_requests(db_file)

    assert request_id == 1
    assert len(requests) == 1
    assert requests[0]["request_status"] == "Pending"
    assert database.find_appointment(db_file, 1)["attendance_status"] == "Completed"


def test_approve_changes_the_appointment_once(tmp_path):
    db_file = make_db(tmp_path)

    database.add_change_request(
        db_file,
        "appointments",
        1,
        "attendance_status",
        "No-Show",
        "Correct attendance record",
    )

    assert database.approve_request(db_file, 1) == "Request 1 approved."
    assert database.find_appointment(db_file, 1)["attendance_status"] == "No-Show"

    assert database.approve_request(db_file, 1) == (
        "Request not found or already reviewed."
    )
    assert database.waiting_requests(db_file) == []


def test_reject_changes_nothing_and_cannot_be_approved_later(tmp_path):
    db_file = make_db(tmp_path)

    database.add_change_request(
        db_file,
        "appointments",
        1,
        "attendance_status",
        "No-Show",
        "Correct attendance record",
    )

    assert database.reject_request(db_file, 1) == "Request 1 rejected."
    assert database.find_appointment(db_file, 1)["attendance_status"] == "Completed"

    assert database.approve_request(db_file, 1) == (
        "Request not found or already reviewed."
    )


def test_appointment_status_report_counts_records(tmp_path):
    db_file = make_db(tmp_path)

    report = database.appointment_status_report(db_file)

    report_counts = {row["attendance_status"]: row["appointments"] for row in report}

    assert report_counts["Completed"] == 2
    assert report_counts["No-Show"] == 1
    assert report_counts["Scheduled"] == 1
    assert report_counts["Cancelled"] == 1


def test_invalid_appointment_status_is_rejected(tmp_path):
    db_file = make_db(tmp_path)

    with pytest.raises(ValueError):
        database.update_appointment_status(db_file, 1, "Late")


def test_update_appointment_status_changes_selected_row(tmp_path):
    db_file = make_db(tmp_path)

    database.update_appointment_status(db_file, 1, "Scheduled")

    appointment = database.find_appointment(db_file, 1)

    assert appointment["attendance_status"] == "Scheduled"


def test_update_appointment_status_leaves_other_row_unchanged(tmp_path):
    db_file = make_db(tmp_path)

    original_status = database.find_appointment(db_file, 2)["attendance_status"]

    database.update_appointment_status(db_file, 1, "No-Show")

    assert database.find_appointment(db_file, 1)["attendance_status"] == "No-Show"

    assert database.find_appointment(db_file, 2)["attendance_status"] == original_status
