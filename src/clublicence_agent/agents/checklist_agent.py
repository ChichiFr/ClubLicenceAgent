from __future__ import annotations

from typing import Any

from clublicence_agent.tools.checklist import get_required_checklist
from clublicence_agent.workflow import load_checklist_config, load_players


CHECKLIST_AGENT_INSTRUCTION = """
You are ChecklistAgent.

Your job is to select the required synthetic club checklist for one player.
When running in a SequentialAgent, use the current player_id from session state
when calling your tool.

Rules:
- Use only the configured checklist rules.
- Do not invent official FFBB requirements.
- Do not change payment status, received documents, or deadlines.
- Return structured checklist data.
"""


def select_required_checklist(player_id: str) -> dict[str, Any]:
    """Select the configured synthetic checklist for one known demo player."""

    players = {player["player_id"]: player for player in load_players()}
    if player_id not in players:
        return {
            "ok": False,
            "error": f"Unknown synthetic player_id: {player_id}",
            "available_player_ids": sorted(players),
        }

    checklist = get_required_checklist(players[player_id], load_checklist_config())

    return {
        "ok": True,
        "agent": "ChecklistAgent",
        "player_id": player_id,
        "checklist": checklist,
    }


def build_checklist_agent() -> Any:
    """Create the ADK checklist agent when google-adk is installed."""

    try:
        from google.adk import Agent
    except ImportError as exc:
        raise RuntimeError(
            "Google ADK is not installed. Install it before running the ADK agent layer."
        ) from exc

    return Agent(
        name="ChecklistAgent",
        model="gemini-flash-latest",
        description="Agent that selects the required synthetic club checklist for one player.",
        instruction=CHECKLIST_AGENT_INSTRUCTION,
        tools=[select_required_checklist],
        output_key="checklist_result",
    )


try:
    checklist_agent = build_checklist_agent()
except RuntimeError:
    checklist_agent = None
