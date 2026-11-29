"""Run the KindSpeechCo assistant and staff review workflow."""

import database
from agent import KindSpeechAgent
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import ASSISTANT_NAME, DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import KindSpeechTools


def create_assistant(use_ollama=True):
    """Create the KindSpeechCo assistant with its tools and models."""
    tools = KindSpeechTools(DB_FILE)
    keyword_model = KeywordModel()

    if use_ollama:
        primary_model = OllamaModel(MODEL_NAME)
        model = FallbackModel(primary_model, keyword_model)
    else:
        model = keyword_model

    return KindSpeechAgent(
        ASSISTANT_NAME,
        INSTRUCTIONS,
        tools,
        model,
    )


def staff_review():
    """Let staff approve or reject pending change requests."""
    requests = database.waiting_requests(DB_FILE)

    if not requests:
        print("There are no pending change requests.")
        return

    print("\n--- Pending Change Requests ---")
    for request in requests:
        print(dict(request))

    request_id = input("\nEnter the request ID to review: ").strip()

    if not request_id.isdigit():
        print("Please enter a valid request ID.")
        return

    decision = input("Approve or reject? ").strip().lower()

    if decision == "approve":
        result = database.approve_request(DB_FILE, int(request_id), "Staff")
    elif decision == "reject":
        result = database.reject_request(DB_FILE, int(request_id), "Staff")
    else:
        print("Please enter approve or reject.")
        return

    print(result)

    print("\n--- Updated Database Records ---")
    print("Clients:", database.all_clients(DB_FILE))
    print("Appointments:", database.all_appointments(DB_FILE))
    print("Lesson plans:", database.all_lesson_plans(DB_FILE))


def main():
    """Run the KindSpeechCo assistant in the terminal."""
    database.create_tables(DB_FILE)
    assistant = create_assistant()

    print(f"Welcome to {ASSISTANT_NAME}!")
    print("Type 'staff' to review change requests.")
    print("Type 'quit' to exit.\n")

    while True:
        user_message = input("You: ").strip()

        if user_message.lower() in ("quit", "exit"):
            print("Assistant: Goodbye!")
            break

        if not user_message:
            continue

        if user_message.lower() == "staff":
            staff_review()
            continue

        response = assistant.respond(user_message)
        print(f"Assistant: {response}\n")


if __name__ == "__main__":
    main()
