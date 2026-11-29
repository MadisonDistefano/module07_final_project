import database
from agent import KindSpeechAgent
from fake_model import FakeModel
from tools import KindSpeechTools


def make_agent(tmp_path, decisions):
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    tools = KindSpeechTools(db_file)
    model = FakeModel(decisions)

    return KindSpeechAgent(
        "KindSpeechCo Assistant",
        "Help staff with business operations.",
        tools,
        model,
    )


def test_agent_looks_up_client_using_tool(tmp_path):
    agent = make_agent(
        tmp_path,
        [
            {"tool": "look_up_clients", "arguments": {}},
            {"text": "Here are the clients, including Jordan."},
        ],
    )

    reply = agent.respond("Can you show me the clients?")

    assert "Jordan" in str(reply)
    assert agent.count_user_messages() == 1


def test_agent_hands_off_medical_questions(tmp_path):
    agent = make_agent(tmp_path, [{"text": "This should not be used."}])

    reply = agent.respond("Can you give me medical advice?")

    assert "qualified staff member" in reply
    assert agent.model.calls == 0


def test_agent_stops_after_maximum_tool_rounds(tmp_path):
    decisions = [
        {"tool": "look_up_clients", "arguments": {}},
        {"tool": "look_up_appointments", "arguments": {}},
        {"tool": "look_up_activities", "arguments": {}},
    ]

    agent = make_agent(tmp_path, decisions)
    reply = agent.respond("Show me the business records.")

    assert "couldn't finish" in reply
    assert agent.model.calls == 3


def test_agent_counts_user_messages(tmp_path):
    agent = make_agent(
        tmp_path,
        [
            {"text": "Hello!"},
            {"text": "How can I help?"},
        ],
    )

    agent.respond("Hi")
    agent.respond("Show me the appointments.")

    assert agent.count_user_messages() == 2


def test_agent_limits_conversation_history(tmp_path):
    agent = make_agent(tmp_path, [{"text": "Hello!"}] * 15)

    for number in range(15):
        agent.respond(f"Message {number}")

    assert len(agent.history) <= 20
