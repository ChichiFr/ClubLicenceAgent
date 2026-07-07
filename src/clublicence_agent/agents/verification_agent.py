from __future__ import annotations

from typing import Any

from clublicence_agent.tools.checklist import get_required_checklist, labels_by_id
from clublicence_agent.tools.verification import detect_missing_items
from clublicence_agent.workflow import load_checklist_config, load_players


VERIFICATION_AGENT_INSTRUCTION = """
You are VerificationAgent.

Your job is to compare one synthetic player file against the selected checklist
and return missing or unclear items.
When running in a SequentialAgent, use the current player_id from session state
when calling your tool.

Rules:
- Use only the configured checklist and synthetic player file.
- Do not invent received documents or missing documents.
- Do not assign the final license status.
- Do not draft emails.
- Do not interpret medical documents; only check whether the required document
  marker is received, missing, or unclear.
"""


def verify_player_file(player_id: str) -> dict[str, Any]:
    """Compare a synthetic player file with its configured checklist."""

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
    label_lookup = labels_by_id(checklist)
    missing_labels = [
        label_lookup.get(item_id, item_id)
        for item_id in missing_result["missing_fields"] + missing_result["missing_documents"]
    ]

    return {
        "ok": True,
        "agent": "VerificationAgent",
        "player_id": player_id,
        "checklist_label": checklist["label"],
        "missing_fields": missing_result["missing_fields"],
        "missing_documents": missing_result["missing_documents"],
        "unclear_items": missing_result["unclear_items"],
        "missing_labels": missing_labels,
    }


def build_verification_agent() -> Any:
    """Create the ADK verification agent when google-adk is installed."""

    try:
        from google.adk import Agent
    except ImportError as exc:
        raise RuntimeError(
            "Google ADK is not installed. Install it before running the ADK agent layer."
        ) from exc

    return Agent(
        name="VerificationAgent",
        model="gemini-flash-latest",
        description="Agent that detects missing or unclear checklist items.",
        instruction=VERIFICATION_AGENT_INSTRUCTION,
        tools=[verify_player_file],
        output_key="verification_result",
    )


try:
    verification_agent = build_verification_agent()
except RuntimeError:
    verification_agent = None
