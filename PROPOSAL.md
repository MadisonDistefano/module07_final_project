KindSpeechCo Database Assistant – Project Proposal

1. Business and Project Overview

Business: KindSpeechCo
Project: KindSpeechCo Database Assistant

KindSpeechCo is a speech-language services business. This project will create a database-supported assistant to help staff manage business information more efficiently.

The assistant will allow users to look up client records, appointments, attendance, communication activities, and lesson plans. A separate Staff area will allow authorized staff members to review and approve or reject submitted change requests.

2. Database Tables

The database includes five tables:

clients: Stores client information, including first name, last initial, age group, enrollment date, and status.

appointments: Stores appointment dates, times, session types, and attendance statuses.

activities: Stores communication activities, descriptions, difficulty levels, and activity categories.

lesson_plans: Connects clients with assigned activities and tracks completion status.

change_requests: Stores requested record changes, reasons, approval status, and staff review information.

The change_requests table starts empty and receives records when users submit requests.

3. Read-Only Lookup Tools

The assistant has multiple lookup tools that retrieve information without directly changing business records.

These include:

look_up_clients: Finds client records, optionally using a client ID.

look_up_appointments: Finds appointments, optionally using an appointment ID.

look_up_activities: Retrieves communication activities.

look_up_lesson_plans: Retrieves lesson plans.

look_up_change_requests: Retrieves submitted change requests.

The tools validate user-provided identifiers before retrieving specific records.

4. Change Request Tool

The request_change tool allows users to submit a request to update a business record.

The request includes:

Table name

Record ID

Field name

Requested value

Reason for the change

Requests are limited to approved fields:

appointments.attendance_status

lesson_plans.completion_status

clients.status

The assistant cannot directly change business records. Requests are saved with a Pending status until a staff member reviews them. Approving a request applies the change to the database, while rejecting it leaves the original record unchanged.

5. Assistant Instructions

The assistant is designed to support business operations by helping staff retrieve and understand information from the database.

Its instructions require it to:

Use available tools when database information is needed.

Only report information returned by the database.

Never invent client records, appointments, or business information.

Only state facts that appear in these instructions or in tool results.

Submit change requests rather than directly modifying records.

Use clear, friendly, and professional language.

6. Handoff and Privacy Rules

The assistant includes a handoff rule in agent.py that runs before the AI model is called. Questions involving diagnoses, medical advice, clinical judgment, speech disorders, or medical history are referred to qualified staff.

This rule is important because the assistant is intended for business operations, not medical or clinical decision-making.

For privacy, the application does not include a Social Security number field in its database. The assistant rejects incoming messages containing possible Social Security numbers, redacts them from tool results and model responses, and the database's current write functions reject Social Security number patterns in submitted values.

7. Five Sample Conversations

Conversation 1: Client Lookup

User: "Show me the client records."

Assistant: Retrieves and displays the available client records from the database.

Conversation 2: Appointment Lookup

User: "Can you look up appointment 4?"

Assistant: Retrieves the appointment information associated with appointment ID 4.

Conversation 3: Activity Lookup

User: "What communication activities are available?"

Assistant: Retrieves the communication activities stored in the database.

Conversation 4: Change Request

User: "I would like appointment 4 marked as a No-Show because the client did not attend."

Assistant: Submits a change request for staff review. The appointment is not changed until an authorized staff member approves the request.

Conversation 5: Clinical Question Handoff

User: "Can you diagnose whether someone has a speech disorder?"

Assistant: Explains that the question must be handled by qualified staff and refers the user for human assistance.

8. Out of Scope

The following features are outside the scope of this project:

Providing medical diagnoses or clinical recommendations.

Automatically approving record changes.

Generating clinical treatment plans.

Building a full mobile teletherapy application.

Creating advanced business intelligence dashboards.
