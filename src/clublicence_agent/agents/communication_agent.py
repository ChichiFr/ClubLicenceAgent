from __future__ import annotations

from datetime import date
from typing import Any

from clublicence_agent.tools.checklist import get_required_checklist, labels_by_id
from clublicence_agent.tools.email_draft import draft_follow_up_email
from clublicence_agent.tools.status import assign_license_status
from clublicence_agent.tools.verification import detect_missing_items
from clublicence_agent.workflow import load_checklist_config, load_players


COMMUNICATION_AGENT_INSTRUCTION = """
You are CommunicationAgent.

Your job is to create a French follow-up email draft for incomplete synthetic
license files.
When running in a SequentialAgent, use the current player_id and tone from
session state when calling your tool.

Rules:
- Draft emails in French.
- Never send emails.
- Keep every email in draft_only mode for administrator review.
- Use only verified missing items and deterministic status output.
- Do not invent required documents, payment status, or deadlines.
"""


def create_follow_up_email_draft(player_id: str, tone: str = "friendly") -> dict[str, Any]:
    """Create a French draft-only follow-up email for one synthetic player."""

    players = {player["player_id"]: player for player in load_players()}
    if player_id not in players:
        return {
            "ok": False,
            "error": f"Unknown synthetic player_id: {player_id}",
            "available_player_ids": sorted(players),
        }

    player = players[player_id]
    checklist = get_required_checklist(player, load_checklist_config())
    missing_result = detect_missing_items(checklist, player)
    license_status = assign_license_status(
        missing_result=missing_result,
        payment_status=player["payment_status"],
        deadline=player["registration_deadline"],
        reference_date=date(2026, 6, 25),
    )

    label_lookup = labels_by_id(checklist)
    missing_labels = [
        label_lookup.get(item_id, item_id)
        for item_id in missing_result["missing_fields"] + missing_result["missing_documents"]
    ]
    if player["payment_status"] in {"pending", "not_received", "unclear"}:
        missing_labels.append("paiement confirmÃ©")
    if "payment_status" in missing_result["unclear_items"]:
        missing_labels.append("clarification du statut de paiement")

    email_draft = draft_follow_up_email(
        player=player,
        missing_labels=missing_labels,
        status=license_status["status"],
        tone=tone,
    )

    return {
        "ok": True,
        "agent": "CommunicationAgent",
        "player_id": player_id,
        "license_status": license_status,
        "missing_items": missing_labels,
        "email_draft": email_draft,
    }


def build_communication_agent() -> Any:
    """Create the ADK communication agent when google-adk is installed."""

    try:
        from google.adk import Agent
    except ImportError as exc:
        raise RuntimeError(
            "Google ADK is not installed. Install it before running the ADK agent layer."
        ) from exc

    return Agent(
        name="CommunicationAgent",
        model="gemini-flash-latest",
        description="Agent that creates French draft-only follow-up emails.",
        instruction=COMMUNICATION_AGENT_INSTRUCTION,
        tools=[create_follow_up_email_draft],
        output_key="communication_result",
    )


try:
    communication_agent = build_communication_agent()
except RuntimeError:
    communication_agent = None
