# agent.py
# Author: Madison DiStefano

import re

from request_router import quick_reply

HANDOFF_WORDS = [
    "diagnosis",
    "diagnose",
    "medical advice",
    "clinical judgment",
    "speech disorder",
    "medical history",
]

MAX_TOOL_ROUNDS = 3
MAX_MESSAGES = 20

SSN_PATTERN = re.compile(r"(?<!\d)(?:\d{3}-\d{2}-\d{4}|\d{9})(?!\d)")


def contains_ssn(value):
    """Check whether a value contains a Social Security number."""
    return bool(SSN_PATTERN.search(str(value)))


def redact_ssns(value):
    """Remove Social Security numbers from information."""

    if isinstance(value, str):
        return SSN_PATTERN.sub("[REDACTED]", value)

    if isinstance(value, dict):
        return {key: redact_ssns(item) for key, item in value.items()}

    if isinstance(value, list):
        return [redact_ssns(item) for item in value]

    if isinstance(value, tuple):
        return tuple(redact_ssns(item) for item in value)

    if contains_ssn(value):
        return "[REDACTED]"

    return value


class KindSpeechAgent:
    """Manage conversations and business tool requests."""

    def __init__(self, name, instructions, tools, model):
        self.name = name
        self.instructions = instructions
        self.tools = tools
        self.model = model
        self.history = []

    def respond(self, user_message):
        """Process a user message while protecting privacy."""

        if contains_ssn(user_message):
            return (
                "For privacy and security, please do not share "
                "Social Security numbers. I cannot process "
                "that information."
            )

        safe_message = redact_ssns(user_message)

        self.history.append(
            {
                "role": "user",
                "content": safe_message,
            }
        )

        self.history = self.history[-MAX_MESSAGES:]

        reply = self.choose_reply(safe_message)

        self.history.append(
            {
                "role": "assistant",
                "content": reply,
            }
        )

        self.history = self.history[-MAX_MESSAGES:]

        return reply

    def choose_reply(self, user_message):
        """Choose the safest and fastest response method."""

        # Refer clinical questions to qualified staff.
        if self.needs_human(user_message.lower()):
            return (
                "That question needs to be handled by a qualified "
                "staff member. I'll pass it along for human assistance."
            )

        # Try a direct database lookup before using AI.
        db_file = getattr(self.tools, "db_file", None)

        if db_file is not None:
            answer = quick_reply(db_file, user_message)

            if answer is not None:
                return redact_ssns(answer)

        # Use the existing AI model for other questions.
        return self.model_reply()

    def needs_human(self, text):
        """Check whether the message needs human assistance."""

        for word in HANDOFF_WORDS:
            if word in text:
                return True

        return False

    def model_reply(self):
        """Allow the model to respond or request business tools."""

        rounds = 0

        while rounds < MAX_TOOL_ROUNDS:
            tool_list = self.tools.tool_list()

            decision = self.model.decide(
                self.instructions,
                self.history,
                tool_list,
            )

            if decision is None:
                return (
                    "Sorry, I can't answer that right now. "
                    "Please try again in a moment."
                )

            if "text" in decision:
                return redact_ssns(decision["text"])

            name = decision["tool"]

            arguments = redact_ssns(decision.get("arguments", {}))

            result = self.tools.run(
                name,
                arguments,
                self.history,
            )

            safe_result = redact_ssns(result)

            self.history.append(
                {
                    "role": "tool",
                    "tool_name": name,
                    "arguments": arguments,
                    "content": safe_result,
                }
            )

            self.history = self.history[-MAX_MESSAGES:]

            rounds += 1

        return (
            "Sorry, I couldn't finish that request. "
            "Please ask a staff member for assistance."
        )

    def count_user_messages(self):
        """Count user messages in the conversation history."""

        count = 0

        for message in self.history:
            if message["role"] == "user":
                count += 1

        return count
