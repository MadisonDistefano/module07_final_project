# request_router.py
# Author: Madison DiStefano

import re
from datetime import date

import database
from tools import KindSpeechTools


def quick_reply(db_file, message):
    """Handle supported business requests without relying on AI."""

    text = message.lower().strip()

    # Prevent approval or rejection through the chatbot.
    if re.search(r"\b(approve|reject)\b", text):
        return "Change requests must be reviewed through the Staff tab."

    # Handle common appointment attendance change requests.
    if re.search(r"\b(change|mark|update|set)\b", text) and "appointment" in text:
        appointment = re.search(r"\bappointment\s+(?:id\s*)?(\d+)\b", text)

        statuses = {
            "no show": "No-Show",
            "completed": "Completed",
            "cancelled": "Cancelled",
            "scheduled": "Scheduled",
        }

        normalized = re.sub(r"[-_]", " ", text)

        matches = [
            value
            for phrase, value in statuses.items()
            if re.search(rf"\b{phrase}\b", normalized)
        ]

        if not appointment:
            return "Please provide the appointment ID."

        if len(matches) != 1:
            return (
                "Please specify one attendance status: "
                "Scheduled, Completed, Cancelled, or No-Show."
            )

        appointment_id = appointment.group(1)
        requested_value = matches[0]

        record = database.find_appointment(db_file, appointment_id)

        if record is None:
            return f"Appointment {appointment_id} was not found."

        if record["attendance_status"] == requested_value:
            return (
                f"Appointment {appointment_id} is already marked as {requested_value}."
            )

        for request in database.waiting_requests(db_file):
            if (
                request["table_name"] == "appointments"
                and str(request["record_id"]) == appointment_id
                and request["field_name"] == "attendance_status"
                and request["requested_value"] == requested_value
            ):
                return (
                    "A matching change request already exists "
                    "and is awaiting staff approval."
                )

        reason = re.search(r"\bbecause\s+(.+)", message, re.IGNORECASE)

        arguments = {
            "table_name": "appointments",
            "record_id": appointment_id,
            "field_name": "attendance_status",
            "requested_value": requested_value,
            "reason": (
                reason.group(1).strip()
                if reason
                else "Attendance change requested through chat."
            ),
        }

        tools = KindSpeechTools(db_file)

        return tools.run(
            "request_change",
            arguments,
            [{"role": "user", "content": message}],
        )

    # Leave other changes to the existing assistant.
    if re.search(
        r"\b(change|update|cancel|reschedule|delete|book|add)\b",
        text,
    ):
        return None

    # Count active clients.
    if re.fullmatch(
        r"how many (active clients|clients are active)"
        r"( do we have)?\??",
        text,
    ):
        clients = database.all_clients(db_file)
        active = sum(client["status"] == "Active" for client in clients)
        return f"KindSpeechCo currently has {active} active clients."

    # Count all clients.
    if re.fullmatch(
        r"how many clients( do we have)?\??",
        text,
    ):
        clients = database.all_clients(db_file)
        return f"KindSpeechCo has {len(clients)} total clients."

    # Check today's appointments.
    if text in (
        "what appointments are scheduled for today?",
        "show me today's appointments",
        "show me today's appointments?",
        "what appointments do we have today?",
    ):
        today = date.today().isoformat()

        appointments = [
            row
            for row in database.all_appointments(db_file)
            if row["appointment_date"] == today
            and row["attendance_status"] == "Scheduled"
        ]

        if not appointments:
            return "There are no appointments scheduled for today."

        lines = ["Today's scheduled appointments:"]

        for row in appointments:
            lines.append(
                f"- {row['appointment_time']} — "
                f"{row['first_name']} {row['last_initial']}. "
                f"({row['session_type']})"
            )

        return "\n".join(lines)

    return None
