"""Tools available to the KindSpeechCo AI assistant."""

import re

import database


def clean(text):
    """Normalize text for comparison."""
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def words(text):
    """Return the words in a piece of text."""
    return set(clean(text).split())


def customer_said(value, history):
    """Check whether a customer provided a value in their messages."""
    if value is None or not history:
        return False

    requested = clean(value)
    if not requested:
        return False

    for message in history:
        if message.get("role") != "user":
            continue

        message_text = clean(message.get("content", ""))
        if f" {requested} " in f" {message_text} ":
            return True

    return False


class KindSpeechTools:
    """Provides safe database lookups and change-request tools."""

    def __init__(self, db_file):
        self.db_file = db_file

    def tool_list(self):
        """Describe the tools the assistant can use."""
        return [
            {
                "name": "look_up_clients",
                "description": "Find all clients or look up one client by ID.",
                "arguments": {"client_id": "Optional client ID"},
            },
            {
                "name": "look_up_appointments",
                "description": "Find all appointments or look up one by ID.",
                "arguments": {"appointment_id": "Optional appointment ID"},
            },
            {
                "name": "look_up_activities",
                "description": "List available communication activities.",
                "arguments": {},
            },
            {
                "name": "look_up_lesson_plans",
                "description": "List lesson plans and their assigned activities.",
                "arguments": {},
            },
            {
                "name": "request_change",
                "description": (
                    "Submit a change request for staff approval. "
                    "Does not directly edit a record."
                ),
                "arguments": {
                    "table_name": "Database table",
                    "record_id": "Record ID",
                    "field_name": "Field to change",
                    "requested_value": "Requested new value",
                    "reason": "Reason for the request",
                },
            },
            {
                "name": "look_up_change_requests",
                "description": "List change requests waiting for staff review.",
                "arguments": {},
            },
        ]

    def run(self, name, arguments, history=None):
        """Run a requested tool using validated arguments."""
        arguments = arguments or {}
        history = history or []

        if name == "look_up_clients":
            client_id = arguments.get("client_id")

            if client_id is not None:
                if not customer_said(client_id, history):
                    return "I can only look up a client ID provided by the customer."
                return database.find_client(self.db_file, client_id)

            return database.all_clients(self.db_file)

        if name == "look_up_appointments":
            appointment_id = arguments.get("appointment_id")

            if appointment_id is not None:
                if not customer_said(appointment_id, history):
                    return (
                        "I can only look up an appointment ID provided by the customer."
                    )
                return database.find_appointment(self.db_file, appointment_id)

            return database.all_appointments(self.db_file)

        if name == "look_up_activities":
            return database.all_activities(self.db_file)

        if name == "look_up_lesson_plans":
            return database.all_lesson_plans(self.db_file)

        if name == "request_change":
            required = [
                "table_name",
                "record_id",
                "field_name",
                "requested_value",
                "reason",
            ]

            missing = [
                field
                for field in required
                if arguments.get(field) is None
                or str(arguments.get(field)).strip() == ""
            ]

            if missing:
                return f"Missing required information: {', '.join(missing)}."

            if not customer_said(arguments["record_id"], history):
                return "The record ID was not provided by the customer."

            if not customer_said(arguments["requested_value"], history):
                return "The requested value was not provided by the customer."

            allowed_fields = {
                "appointments": {"attendance_status"},
                "lesson_plans": {"completion_status"},
                "clients": {"status"},
            }

            table_name = arguments["table_name"]
            field_name = arguments["field_name"]

            if field_name not in allowed_fields.get(table_name, set()):
                return "That table or field cannot be changed."

            request_id = database.add_change_request(
                self.db_file,
                table_name,
                arguments["record_id"],
                field_name,
                arguments["requested_value"],
                arguments["reason"],
            )

            return (
                f"Change request {request_id} submitted for staff approval. "
                "The record has not been changed."
            )

        if name == "look_up_change_requests":
            return database.waiting_requests(self.db_file)

        return f"Unknown tool: {name}"
