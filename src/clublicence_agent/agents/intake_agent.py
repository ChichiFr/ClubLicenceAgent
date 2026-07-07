from __future__ import annotations

from typing import Any

from clublicence_agent.workflow import load_players


INTAKE_AGENT_INSTRUCTION = """
You are IntakeAgent.

Your job is to inspect one synthetic player file and return basic registration
facts needed by the rest of the license workflow.
When running in a SequentialAgent, use the current player_id from session state
when calling your tool.

Rules:
- Use only synthetic demo player data loaded from the local fixture.
- Do not invent player identity, contact details, payment status, or deadlines.
- Do not decide the final license status.
- Do not select the checklist.
- Return structured player facts for downstream agents.
"""


def inspect_player_file(player_id: str) -> dict[str, Any]:
    """Return basic registration facts for one known synthetic player."""

    players = {player["player_id"]: player for player in load_players()}
    if player_id not in players:
        return {
            "ok": False,
            "error": f"Unknown synthetic player_id: {player_id}",
            "available_player_ids": sorted(players),
        }

    player = players[player_id]
    parent_or_guardian_name = player.get("parent_or_guardian_name", "")
    contact_email = player.get("contact_email", "")
    contact_phone = player.get("contact_phone", "")

    return {
        "ok": True,
        "agent": "IntakeAgent",
        "player_id": player["player_id"],
        "player_name": f"{player['first_name']} {player['last_name']}",
        "age_category": player["age_category"],
        "is_minor": player["is_minor"],
        "parent_guardian_required": player["is_minor"],
        "has_parent_guardian": bool(parent_or_guardian_name.strip()),
        "contact_email_present": bool(contact_email.strip()),
        "contact_phone_present": bool(contact_phone.strip()),
        "payment_status": player["payment_status"],
        "registration_deadline": player["registration_deadline"],
        "previous_club_transfer": player.get("previous_club_transfer", False),
    }


def build_intake_agent() -> Any:
    """Create the ADK intake agent when google-adk is installed."""

    try:
        from google.adk import Agent
    except ImportError as exc:
        raise RuntimeError(
            "Google ADK is not installed. Install it before running the ADK agent layer."
        ) from exc

    return Agent(
        name="IntakeAgent",
        model="gemini-flash-latest",
        description="Agent that inspects synthetic player registration facts.",
        instruction=INTAKE_AGENT_INSTRUCTION,
        tools=[inspect_player_file],
        output_key="intake_result",
    )


try:
    intake_agent = build_intake_agent()
except RuntimeError:
    intake_agent = None
