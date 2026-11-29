# keyword_model.py
# Author: Madison DiStefano


class KeywordModel:
    """A stand-in model that uses keywords instead of an AI service."""

    def decide(self, instructions, history, tools):
        """Return a reply or tool request based on the latest message."""
        last = history[-1]

        if last["role"] == "tool":
            return {"text": str(last["content"])}

        text = last["content"].lower()

        if any(word in text for word in ["hello", "hi", "hey"]):
            return {"text": "Hello! Welcome to KindSpeechCo. How can I help you?"}

        if "change request" in text or "pending request" in text:
            return {
                "tool": "look_up_change_requests",
                "arguments": {},
            }

        if "appointment" in text or "schedule" in text:
            return {
                "tool": "look_up_appointments",
                "arguments": {},
            }

        if "client" in text:
            return {
                "tool": "look_up_clients",
                "arguments": {},
            }

        if "activity" in text or "activities" in text:
            return {
                "tool": "look_up_activities",
                "arguments": {},
            }

        if "lesson plan" in text or "lesson plans" in text:
            return {
                "tool": "look_up_lesson_plans",
                "arguments": {},
            }

        return {
            "text": (
                "I'm not sure how to help with that. I can look up "
                "clients, appointments, activities, lesson plans, "
                "or pending change requests."
            )
        }
