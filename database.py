"""Database functions for the KindSpeechCo assistant."""

import re
import sqlite3

SSN_PATTERN = re.compile(r"(?<!\d)(?:\d{3}-\d{2}-\d{4}|\d{9})(?!\d)")


def reject_ssn(value):
    """Prevent Social Security numbers from being stored."""
    if isinstance(value, str) and SSN_PATTERN.search(value):
        raise ValueError(
            "Social Security numbers cannot be stored in this application."
        )

    if isinstance(value, dict):
        for item in value.values():
            reject_ssn(item)

    if isinstance(value, (list, tuple)):
        for item in value:
            reject_ssn(item)


def connect(db_file):
    """Connect to the database and enable foreign keys."""
    connection = sqlite3.connect(db_file)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def query_all(db_file, sql, parameters=()):
    """Return all matching rows as dictionaries."""
    with connect(db_file) as connection:
        rows = connection.execute(sql, parameters).fetchall()
        return [dict(row) for row in rows]


def query_one(db_file, sql, parameters=()):
    """Return one matching row as a dictionary."""
    with connect(db_file) as connection:
        row = connection.execute(sql, parameters).fetchone()
        return dict(row) if row else None


def change(db_file, sql, parameters=()):
    """Run a database change and return the number of affected rows."""
    reject_ssn(parameters)

    with connect(db_file) as connection:
        cursor = connection.execute(sql, parameters)
        return cursor.rowcount


def create_tables(db_file):
    """Create the database tables from schema.sql."""
    with open("schema.sql", encoding="utf-8") as file:
        schema = file.read()

    with connect(db_file) as connection:
        connection.executescript(schema)


def all_clients(db_file):
    """Return all clients."""
    return query_all(
        db_file,
        "SELECT * FROM clients ORDER BY client_id",
    )


def find_client(db_file, client_id):
    """Find a client by ID."""
    return query_one(
        db_file,
        "SELECT * FROM clients WHERE client_id = ?",
        (client_id,),
    )


def all_appointments(db_file):
    """Return appointments with client names."""
    sql = """
        SELECT appointments.*, clients.first_name, clients.last_initial
        FROM appointments
        JOIN clients ON appointments.client_id = clients.client_id
        ORDER BY appointment_date, appointment_time
    """
    return query_all(db_file, sql)


def find_appointment(db_file, appointment_id):
    """Find an appointment by ID."""
    return query_one(
        db_file,
        "SELECT * FROM appointments WHERE appointment_id = ?",
        (appointment_id,),
    )


def all_activities(db_file):
    """Return all activities."""
    return query_all(
        db_file,
        "SELECT * FROM activities ORDER BY activity_id",
    )


def all_lesson_plans(db_file):
    """Return lesson plans with client and activity names."""
    sql = """
        SELECT lesson_plans.*, clients.first_name, activities.activity_name
        FROM lesson_plans
        JOIN clients ON lesson_plans.client_id = clients.client_id
        JOIN activities ON lesson_plans.activity_id = activities.activity_id
        ORDER BY lesson_plan_id
    """
    return query_all(db_file, sql)


def add_change_request(
    db_file, table_name, record_id, field_name, requested_value, reason
):
    """Submit a change request for staff approval."""
    reject_ssn((table_name, requested_value, reason))

    sql = """
        INSERT INTO change_requests
        (table_name, record_id, field_name, requested_value, reason)
        VALUES (?, ?, ?, ?, ?)
    """
    with connect(db_file) as connection:
        cursor = connection.execute(
            sql,
            (table_name, record_id, field_name, requested_value, reason),
        )
        return cursor.lastrowid


def waiting_requests(db_file):
    """Return change requests waiting for staff review."""
    return query_all(
        db_file,
        """
        SELECT * FROM change_requests
        WHERE request_status = 'Pending'
        ORDER BY submitted_at, request_id
        """,
    )


def all_change_requests(db_file):
    """Return all change requests."""
    return query_all(
        db_file,
        "SELECT * FROM change_requests ORDER BY request_id",
    )


def review_request(db_file, request_id, decision, reviewed_by="Staff"):
    """Approve or reject a pending change request."""
    if decision not in ("Approved", "Rejected"):
        raise ValueError("Decision must be Approved or Rejected.")

    reject_ssn(reviewed_by)

    with connect(db_file) as connection:
        request = connection.execute(
            """
            SELECT * FROM change_requests
            WHERE request_id = ? AND request_status = 'Pending'
            """,
            (request_id,),
        ).fetchone()

        if request is None:
            return "Request not found or already reviewed."

        if decision == "Approved":
            allowed_fields = {
                "appointments": {"attendance_status"},
                "lesson_plans": {"completion_status"},
                "clients": {"status"},
            }

            table_name = request["table_name"]
            field_name = request["field_name"]

            if field_name not in allowed_fields.get(table_name, set()):
                raise ValueError("This field cannot be changed.")

            allowed_values = {
                ("appointments", "attendance_status"): {
                    "Scheduled",
                    "Completed",
                    "Cancelled",
                    "No-Show",
                },
                ("lesson_plans", "completion_status"): {
                    "Assigned",
                    "In Progress",
                    "Completed",
                },
                ("clients", "status"): {"Active", "Inactive"},
            }

            if (
                request["requested_value"]
                not in allowed_values[(table_name, field_name)]
            ):
                raise ValueError("This requested value is not allowed.")

            connection.execute(
                f"UPDATE {table_name} SET {field_name} = ? WHERE "
                f"{table_name[:-1] + '_id' if table_name != 'clients' else 'client_id'} = ?",
                (request["requested_value"], request["record_id"]),
            )

        connection.execute(
            """
            UPDATE change_requests
            SET request_status = ?, reviewed_at = CURRENT_TIMESTAMP,
                reviewed_by = ?
            WHERE request_id = ?
            """,
            (decision, reviewed_by, request_id),
        )

    return f"Request {request_id} {decision.lower()}."


def approve_request(db_file, request_id, reviewed_by="Staff"):
    """Approve a pending change request."""
    return review_request(db_file, request_id, "Approved", reviewed_by)


def reject_request(db_file, request_id, reviewed_by="Staff"):
    """Reject a pending change request."""
    return review_request(db_file, request_id, "Rejected", reviewed_by)


def appointment_status_report(db_file):
    """Count appointments grouped by attendance status."""
    sql = """
        SELECT attendance_status, COUNT(*) AS appointments
        FROM appointments
        GROUP BY attendance_status
        ORDER BY attendance_status
    """
    return query_all(db_file, sql)


def update_appointment_status(db_file, appointment_id, attendance_status):
    """Update the attendance status of one appointment."""
    allowed = {"Scheduled", "Completed", "Cancelled", "No-Show"}
    if attendance_status not in allowed:
        raise ValueError("Invalid attendance status.")

    return change(
        db_file,
        """
        UPDATE appointments
        SET attendance_status = ?
        WHERE appointment_id = ?
        """,
        (attendance_status, appointment_id),
    )


def reset_database(db_file):
    """Delete all five tables and rebuild them from schema.sql."""
    conn = sqlite3.connect(db_file)
    conn.execute("DROP TABLE IF EXISTS change_requests")
    conn.execute("DROP TABLE IF EXISTS lesson_plans")
    conn.execute("DROP TABLE IF EXISTS appointments")
    conn.execute("DROP TABLE IF EXISTS activities")
    conn.execute("DROP TABLE IF EXISTS clients")
    conn.commit()
    conn.close()
    create_tables(db_file)
