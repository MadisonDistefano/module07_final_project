# agent.py
# Author: Madison DiStefano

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


class KindSpeechAgent:
    """A KindSpeechCo assistant. The model decides; tools handle requests."""

    def __init__(self, name, instructions, tools, model):
        """Set up the agent with its instructions, tools, model, and history."""
        self.name = name
        self.instructions = instructions
        self.tools = tools
        self.model = model
        self.history = []

    def respond(self, user_message):
        """Record the message, choose a reply, and return it."""
        self.history.append({"role": "user", "content": user_message})
        self.history = self.history[-MAX_MESSAGES:]

        reply = self.choose_reply(user_message)

        self.history.append({"role": "assistant", "content": reply})
        self.history = self.history[-MAX_MESSAGES:]

        return reply

    def choose_reply(self, user_message):
        """Hand off clinical questions to staff and send other questions to the model."""
        if self.needs_human(user_message.lower()):
            return (
                "That question needs to be handled by a qualified staff member. "
                "I'll pass it along for human assistance."
            )

        return self.model_reply()

    def needs_human(self, text):
        """Check whether the message needs human assistance."""
        for word in HANDOFF_WORDS:
            if word in text:
                return True

        return False

    def model_reply(self):
        """Ask the model and run requested tools within the round limit."""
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
                return decision["text"]

            name = decision["tool"]
            arguments = decision.get("arguments", {})
            result = self.tools.run(name, arguments, self.history)

            self.history.append(
                {
                    "role": "tool",
                    "tool_name": name,
                    "arguments": arguments,
                    "content": result,
                }
            )
            self.history = self.history[-MAX_MESSAGES:]

            rounds += 1

        return (
            "Sorry, I couldn't finish that request. "
            "Please ask a staff member for assistance."
        )

    def count_user_messages(self):
        """Return the number of user messages in the conversation."""
        count = 0

        for message in self.history:
            if message["role"] == "user":
                count += 1

        return count
