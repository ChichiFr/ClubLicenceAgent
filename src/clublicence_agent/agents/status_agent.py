from __future__ import annotations

from datetime import date
from typing import Any

from clublicence_agent.tools.checklist import get_required_checklist
from clublicence_agent.tools.status import assign_license_status, recommended_action
from clublicence_agent.tools.verification import detect_missing_items
from clublicence_agent.workflow import load_checklist_config, load_players


STATUS_AGENT_INSTRUCTION = """
You are StatusAgent.

Your job is to assign one deterministic administrative license status from
verified missing items, payment status, and the registration deadline.
When running in a SequentialAgent, use the current player_id from session state
when calling your tool.

Rules:
- Use only deterministic status rules.
- Do not invent payment status, received documents, missing items, or deadlines.
- Do not draft emails.
- Do not update the dashboard.
- Return the machine-readable status and the recommended next action.
"""


def assign_player_license_status(player_id: str) -> dict[str, Any]:
    """Assign the deterministic license status for one synthetic player."""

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

    return {
        "ok": True,
        "agent": "StatusAgent",
        "player_id": player_id,
        "license_status": license_status,
        "recommended_action": recommended_action(license_status["status"]),
        "missing_result": missing_result,
    }


def build_status_agent() -> Any:
    """Create the ADK status agent when google-adk is installed."""

    try:
        from google.adk import Agent
    except ImportError as exc:
        raise RuntimeError(
            "Google ADK is not installed. Install it before running the ADK agent layer."
        ) from exc

    return Agent(
        name="StatusAgent",
        model="gemini-flash-latest",
        description="Agent that assigns deterministic license status.",
        instruction=STATUS_AGENT_INSTRUCTION,
        tools=[assign_player_license_status],
        output_key="status_result",
    )


try:
    status_agent = build_status_agent()
except RuntimeError:
    status_agent = None
