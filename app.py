# app.py
# Author: Madison DiStefano

import streamlit as st

from agent import KindSpeechAgent
from database import (
    all_appointments,
    all_clients,
    appointment_status_report,
    approve_request,
    create_tables,
    reject_request,
    update_appointment_status,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import ASSISTANT_NAME, DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import KindSpeechTools

# Configure the website
st.set_page_config(
    page_title="KindSpeechCo",
    page_icon="🌊",
    layout="wide",
)

# Initialize the database
create_tables(DB_FILE)

COURSE_MODEL = "AI assistant with keyword fallback"
KEYWORDS_ONLY = "Keyword rules only (no AI)"

ATTENDANCE_STATUSES = [
    "Scheduled",
    "Completed",
    "Cancelled",
    "No-Show",
]


def make_model(choice):
    """Select the assistant's operating model."""
    if choice == KEYWORDS_ONLY:
        return KeywordModel()

    return FallbackModel(
        OllamaModel(MODEL_NAME),
        KeywordModel(),
    )


# Website header
st.title("🌊 KindSpeechCo")
st.caption("Communication. Confidence. Connection.")

# Sidebar
with st.sidebar:
    st.header("Assistant Settings")

    choice = st.radio(
        "Operating mode",
        [COURSE_MODEL, KEYWORDS_ONLY],
    )

    st.info("Local database features can operate without internet.")

    if choice == KEYWORDS_ONLY:
        st.caption("Keyword mode supports basic database lookups.")

    if st.button("Clear conversation"):
        if "bot" in st.session_state:
            st.session_state.bot.history.clear()
        st.rerun()


# Preserve the assistant between page reruns
if "bot" not in st.session_state:
    st.session_state.bot = KindSpeechAgent(
        ASSISTANT_NAME,
        INSTRUCTIONS,
        KindSpeechTools(DB_FILE),
        make_model(choice),
    )

bot = st.session_state.bot
bot.model = make_model(choice)

# Main navigation
chat_tab, staff_tab = st.tabs(["💬 Chat", "📊 Staff"])


# CHAT TAB
with chat_tab:
    st.subheader("KindSpeechCo Business Assistant")

    st.caption("Staff administrative assistant")

    st.write(
        "Ask about clients, appointments, communication "
        "activities, lesson plans, or pending change requests."
    )

    for message in bot.history:
        if message["role"] in ("user", "assistant"):
            with st.chat_message(message["role"]):
                st.markdown(str(message["content"]).replace("$", "\\$"))

    user_message = st.chat_input("How can I help you today?")

    if user_message:
        with st.spinner("Thinking..."):
            reply = bot.respond(user_message)

        if not bot.history or bot.history[-1]["content"] != reply:
            st.warning(reply)
        else:
            st.rerun()


# STAFF TAB
with staff_tab:
    st.subheader("Staff Management Dashboard")

    st.caption(
        "Manage client records, appointments, "
        "business reports, and administrative requests."
    )

    # Display feedback after an action
    if "notice" in st.session_state:
        st.info(st.session_state.pop("notice"))

    # Retrieve current business records
    clients = all_clients(DB_FILE)
    appointments = all_appointments(DB_FILE)
    requests = waiting_requests(DB_FILE)

    active_clients = sum(client["status"] == "Active" for client in clients)

    # BUSINESS KPI CARDS
    st.header("Business Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Clients", len(clients))
    col2.metric("Active Clients", active_clients)
    col3.metric("Appointments", len(appointments))
    col4.metric("Pending Requests", len(requests))

    st.divider()

    # CHANGE REQUEST APPROVALS
    st.header("Pending Change Requests")

    if not requests:
        st.info("There are no pending change requests.")

    for request in requests:
        request_id = request["request_id"]

        with st.container(border=True):
            st.subheader(f"Request #{request_id}")

            st.text(f"Table: {request['table_name']}")

            st.text(f"Record ID: {request['record_id']}")

            st.text(f"Field: {request['field_name']}")

            st.text(f"Requested value: {request['requested_value']}")

            st.text(f"Reason: {request['reason']}")

            approve_col, reject_col = st.columns(2)

            if approve_col.button(
                "Approve",
                key=f"approve_{request_id}",
            ):
                result = approve_request(
                    DB_FILE,
                    request_id,
                )

                st.session_state.notice = result
                st.rerun()

            if reject_col.button(
                "Reject",
                key=f"reject_{request_id}",
            ):
                result = reject_request(
                    DB_FILE,
                    request_id,
                )

                st.session_state.notice = result
                st.rerun()

    st.divider()

    # BUSINESS RECORDS
    st.header("Client Records")

    st.dataframe(
        clients,
        hide_index=True,
    )

    st.header("Appointment Records")

    st.dataframe(
        appointments,
        hide_index=True,
    )

    st.divider()

    # BUSINESS REPORT
    st.header("Appointment Status Report")

    report = appointment_status_report(DB_FILE)

    if report:
        st.dataframe(
            report,
            hide_index=True,
        )

        st.bar_chart(
            report,
            x="attendance_status",
            y="appointments",
        )

    else:
        st.info("No appointment data is available.")

    st.divider()

    # EDIT APPOINTMENT ATTENDANCE
    st.header("Edit Appointment Attendance")

    if appointments:
        appointment_options = {
            row["appointment_id"]: (
                f"#{row['appointment_id']} - "
                f"{row['first_name']} {row['last_initial']}. - "
                f"{row['appointment_date']} - "
                f"{row['appointment_time']}"
            )
            for row in appointments
        }

        with st.form("edit_appointment_form"):
            appointment_id = st.selectbox(
                "Select an appointment",
                options=list(appointment_options),
                format_func=lambda value: appointment_options[value],
            )

            attendance_status = st.selectbox(
                "New attendance status",
                ATTENDANCE_STATUSES,
            )

            submitted = st.form_submit_button("Save Attendance Status")

            if submitted:
                updated = update_appointment_status(
                    DB_FILE,
                    appointment_id,
                    attendance_status,
                )

                if updated:
                    st.session_state.notice = (
                        f"Appointment #{appointment_id} updated to {attendance_status}."
                    )
                else:
                    st.session_state.notice = "No appointment was updated."

                st.rerun()

    else:
        st.info("There are no appointments to edit.")
