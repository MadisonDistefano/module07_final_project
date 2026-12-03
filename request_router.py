# request_router.py
# Author: Madison DiStefano

import re
from datetime import date

import database


def quick_reply(db_file, message):
    """Answer supported business questions without using AI."""

    text = message.lower().strip()

    # Leave requests to change records to the existing agent.
    if re.search(
        r"\b(change|update|cancel|reschedule|delete|approve|reject|book|add)\b",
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

    # Let the existing assistant handle other questions.
    return None
