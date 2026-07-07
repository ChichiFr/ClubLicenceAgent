from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import streamlit as st


if __package__ is None or __package__ == "":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from clublicence_agent.workflow import load_checklist_config, load_players, run_license_workflow
from clublicence_agent.agents.orchestrator import run_multi_agent_workflow

STATUS_LABELS_EN = {
    "complete_ready_for_review": "Complete - ready for human review",
    "incomplete_waiting_on_player_or_parent": "Incomplete - waiting on player or parent",
    "needs_clarification": "Needs clarification",
    "payment_pending": "Payment pending",
    "high_priority": "High priority",
}

STATUS_REASONS_EN = {
    "complete_ready_for_review": "No required item is missing and payment is confirmed.",
    "incomplete_waiting_on_player_or_parent": "One or more required documents are missing.",
    "needs_clarification": "Required information is missing or unclear.",
    "payment_pending": "The administrative file is complete, but payment is not confirmed.",
    "high_priority": "The file is incomplete and the deadline is approaching.",
}

RECOMMENDED_ACTIONS_EN = {
    "complete_ready_for_review": "Review the file before human validation.",
    "incomplete_waiting_on_player_or_parent": "Send a reminder with the missing items.",
    "needs_clarification": "Contact the family to clarify the file.",
    "payment_pending": "Send a payment reminder.",
    "high_priority": "Send a priority reminder and follow up quickly.",
}

ITEM_LABELS_EN = {
    "identity_info": "player identity information",
    "date_of_birth": "date of birth",
    "contact_info": "contact details",
    "age_category": "age category",
    "parent_guardian_info": "parent or guardian information",
    "parental_authorization": "parental authorization",
    "medical_certificate_or_health_questionnaire": "medical certificate or health questionnaire",
    "photo": "identity photo",
    "payment_confirmation": "payment confirmation",
    "insurance_confirmation": "insurance choice or confirmation",
    "transfer_information": "previous club transfer information",
}


st.set_page_config(page_title="ClubLicence Agent", page_icon="basketball", layout="wide")

st.title("ClubLicence Agent")
st.caption("Administrative assistant for synthetic French basketball license files")
st.info(
    "Demo safety notice: this app uses synthetic data only. It does not submit official licenses, "
    "interpret medical documents, process payments, or send emails automatically. Every email is "
    "draft-only and requires administrator review."
)

players = load_players()
checklist_config = load_checklist_config()

with st.sidebar:
    st.header("Agent controls")
    selected_player_id = st.selectbox(
        "Choose a player",
        options=[player["player_id"] for player in players],
        format_func=lambda player_id: next(
            f"{p['first_name']} {p['last_name']} ({p['age_category']})"
            for p in players
            if p["player_id"] == player_id
        ),
    )
    workflow_mode = st.selectbox("Workflow mode", options=["Deterministic", "Multi-agent"])
    tone = st.selectbox("Email tone", options=["friendly", "formal", "urgent"])
    run_check = st.button("Run license check", type="primary")

selected_player = next(player for player in players if player["player_id"] == selected_player_id)

st.subheader("Club dashboard")

summary_cols = st.columns(4)
results = [
    run_license_workflow(player, checklist_config, reference_date=date(2026, 6, 25))
    for player in players
]

complete_count = sum(1 for result in results if result["license_status"]["status"] == "complete_ready_for_review")
draft_count = sum(1 for result in results if result["email_draft"]["created"])
priority_count = sum(1 for result in results if result["license_status"]["status"] == "high_priority")

summary_cols[0].metric("Total players", len(players))
summary_cols[1].metric("Complete files", complete_count)
summary_cols[2].metric("Drafts to review", draft_count)
summary_cols[3].metric("High priority", priority_count)

st.divider()

left, right = st.columns([1, 1])

with left:
    st.subheader("Player file")
    st.write(f"**Name:** {selected_player['first_name']} {selected_player['last_name']}")
    st.write(f"**Category:** {selected_player['age_category']}")
    st.write(f"**Minor:** {'Yes' if selected_player['is_minor'] else 'No'}")
    st.write(f"**Contact:** {selected_player['contact_email'] or 'Missing'}")
    st.write(f"**Payment:** {selected_player['payment_status']}")
    st.write(f"**Deadline:** {selected_player['registration_deadline']}")

    with st.expander("Received documents"):
        st.write(selected_player["received_documents"])

with right:
    st.subheader("Agent result")

    if run_check:
        if workflow_mode == "Multi-agent":
            result = run_multi_agent_workflow(selected_player_id, tone=tone)
            if not result["ok"]:
                st.error(result["error"])
                st.stop()
            status_code = result["license_status"]["status"]
            missing_display_labels = [ITEM_LABELS_EN.get(item_id, item_id) for item_id in result["verification"]["missing_fields"]]
            missing_display_labels += [
                ITEM_LABELS_EN.get(item_id, item_id) for item_id in result["verification"]["missing_documents"]
            ]
            missing_display_labels += [
                ITEM_LABELS_EN.get(item_id, item_id) for item_id in result["verification"]["unclear_items"]
            ]
            if selected_player["payment_status"] in {"pending", "not_received", "unclear"}:
                missing_display_labels.append("confirmed payment")
            if "payment_status" in result["verification"]["unclear_items"]:
                missing_display_labels.append("payment status clarification")
            checklist_label = result["checklist"]["checklist"]["label"]
            recommended_action_text = result["status"]["recommended_action"]
            activity_events = result["agent_steps"]
        else:
            result = run_license_workflow(
                selected_player,
                checklist_config,
                tone=tone,
                reference_date=date(2026, 6, 25),
            )
            status_code = result["license_status"]["status"]
            missing_item_ids = (
                result["missing_result"]["missing_fields"]
                + result["missing_result"]["missing_documents"]
                + result["missing_result"]["unclear_items"]
            )
            missing_display_labels = [ITEM_LABELS_EN.get(item_id, item_id) for item_id in missing_item_ids]
            if selected_player["payment_status"] in {"pending", "not_received", "unclear"}:
                missing_display_labels.append("confirmed payment")
            if "payment_status" in result["missing_result"]["unclear_items"]:
                missing_display_labels.append("payment status clarification")
            checklist_label = result["checklist"]["label"]
            recommended_action_text = RECOMMENDED_ACTIONS_EN[status_code]
            activity_events = result["activity_events"]

        status_code = result["license_status"]["status"]

        st.write(f"**Workflow mode:** {workflow_mode}")
        st.write(f"**Checklist:** {checklist_label}")
        st.write(f"**Status:** {STATUS_LABELS_EN[status_code]}")
        st.write(f"**Reason:** {STATUS_REASONS_EN[status_code]}")
        st.write(f"**Recommended action:** {recommended_action_text}")

        if missing_display_labels:
            st.warning("Missing or unclear items")
            for label in missing_display_labels:
                st.write(f"- {label}")
        else:
            st.success("No required item is missing.")

        st.subheader("Automatically generated email")
        if result["email_draft"]["created"]:
            st.write(f"**Subject:** {result['email_draft']['subject']}")
            st.text_area("Draft for administrator review", result["email_draft"]["body"], height=260)
            st.info("MVP mode: draft only. No real email is sent.")
        else:
            st.success(result["email_draft"]["reason"])

        st.subheader("Activity log")
        for index, event in enumerate(activity_events, start=1):
            st.write(f"{index}. {event}")
    else:
        st.info('Click "Run license check" to run the workflow for this player.')

st.divider()

st.subheader("File overview")
table_rows = [
    {
        "Player": f"{result['player']['first_name']} {result['player']['last_name']}",
        "Category": result["player"]["age_category"],
        "Status": STATUS_LABELS_EN[result["license_status"]["status"]],
        "Payment": result["player"]["payment_status"],
        "Email draft": "Yes" if result["email_draft"]["created"] else "No",
    }
    for result in results
]
st.dataframe(table_rows, use_container_width=True, hide_index=True)
