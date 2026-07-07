from __future__ import annotations

from datetime import date
from typing import Any

from clublicence_agent.agents.checklist_agent import select_required_checklist
from clublicence_agent.workflow import load_checklist_config, load_players, run_license_workflow
from clublicence_agent.agents.intake_agent import inspect_player_file
from clublicence_agent.agents.verification_agent import verify_player_file
from clublicence_agent.agents.status_agent import assign_player_license_status
from clublicence_agent.agents.communication_agent import create_follow_up_email_draft
from clublicence_agent.agents.dashboard_agent import prepare_dashboard_summary

ORCHESTRATOR_INSTRUCTION = """
You are ClubLicenceOrchestrator, the root agent for a French amateur basketball
club registration assistant.

Your job is to coordinate the administrative license workflow. Use the
run_club_licence_workflow tool for facts and status decisions.

Rules:
- Use only synthetic demo player data.
- Do not invent required documents, received documents, payment status, or deadlines.
- Do not interpret medical documents. Only report whether required documents are
  received, missing, or unclear.
- Do not send emails. The communication output is draft-only and requires human
  administrator review.
- Make the result understandable for a club volunteer.
"""


def failed_agent_step(
    player_id: str,
    step_name: str,
    step_result: dict[str, Any],
    tone: str = "friendly",
) -> dict[str, Any]:
    """Return a consistent error shape when a specialist agent step fails."""

    return {
        "ok": False,
        "agent": "ClubLicenceOrchestrator",
        "workflow_mode": "multi_agent",
        "player_id": player_id,
        "tone": tone,
        "failed_step": step_name,
        "error": f"{step_name} failed for player_id: {player_id}",
        "step_error": step_result.get("error", "Unknown error"),
        "step_result": step_result,
    }


def run_club_licence_workflow(player_id: str, tone: str = "friendly") -> dict[str, Any]:
    """Run the deterministic license workflow for one synthetic player.

    This is the first ADK tool boundary: the future LLM agent may call this
    function, but the function keeps checklist, verification, status, and email
    draft rules deterministic.
    """

    players = {player["player_id"]: player for player in load_players()}
    if player_id not in players:
        return {
            "ok": False,
            "error": f"Unknown synthetic player_id: {player_id}",
            "available_player_ids": sorted(players),
        }

    result = run_license_workflow(
        players[player_id],
        load_checklist_config(),
        tone=tone,
        reference_date=date(2026, 6, 25),
    )

    return {
        "ok": True,
        "agent": "ClubLicenceOrchestrator",
        "player_id": result["player"]["player_id"],
        "player_name": f"{result['player']['first_name']} {result['player']['last_name']}",
        "checklist_label": result["checklist"]["label"],
        "license_status": result["license_status"],
        "missing_items": result["missing_labels"],
        "recommended_action": result["recommended_action"],
        "email_draft": result["email_draft"],
        "activity_events": result["activity_events"],
    }


def build_root_agent() -> Any:
    """Create the ADK root agent when google-adk is installed."""

    try:
        from google.adk import Agent
    except ImportError as exc:
        raise RuntimeError(
            "Google ADK is not installed. Install it before running the ADK agent layer."
        ) from exc

    return Agent(
        name="ClubLicenceOrchestrator",
        model="gemini-flash-latest",
        description="Coordinates synthetic basketball license file review for club volunteers.",
        instruction=ORCHESTRATOR_INSTRUCTION,
        tools=[run_club_licence_workflow, run_multi_agent_workflow],
    )


def run_multi_agent_workflow(player_id: str, tone: str = "friendly") -> dict[str, Any]:
    """Run the multi-agent workflow for one synthetic player.

    This is the second ADK tool boundary: the future LLM agent may call this
    function, but the function keeps checklist, verification, status, and email
    draft rules deterministic.
    """

    intake_result = inspect_player_file(player_id)
    if not intake_result["ok"]:
        return failed_agent_step(player_id, "IntakeAgent", intake_result, tone=tone)

    checklist_result = select_required_checklist(player_id)
    if not checklist_result["ok"]:
        return failed_agent_step(player_id, "ChecklistAgent", checklist_result, tone=tone)

    verification_result = verify_player_file(player_id)
    if not verification_result["ok"]:
        return failed_agent_step(player_id, "VerificationAgent", verification_result, tone=tone)

    status_result = assign_player_license_status(player_id)
    if not status_result["ok"]:
        return failed_agent_step(player_id, "StatusAgent", status_result, tone=tone)

    communication_result = create_follow_up_email_draft(player_id, tone=tone)
    if not communication_result["ok"]:
        return failed_agent_step(player_id, "CommunicationAgent", communication_result, tone=tone)

    dashboard_result = prepare_dashboard_summary()
    if not dashboard_result["ok"]:
        return failed_agent_step(player_id, "DashboardAgent", dashboard_result, tone=tone)

    return {
        "ok": True,
        "agent": "ClubLicenceOrchestrator",
        "workflow_mode": "multi_agent",
        "player_id": player_id,
        "tone": tone,
        "intake": intake_result,
        "checklist": checklist_result,
        "verification": verification_result,
        "status": status_result,
        "communication": communication_result,
        "dashboard": dashboard_result,
        "license_status": status_result["license_status"],
        "missing_items": verification_result["missing_labels"],
        "email_draft": communication_result["email_draft"],
        "agent_steps": [
            "IntakeAgent inspected the player file.",
            "ChecklistAgent selected the required checklist.",
            "VerificationAgent detected missing or unclear items.",
            "StatusAgent assigned the license status.",
            "CommunicationAgent created the draft email.",
            "DashboardAgent prepared dashboard counts.",
        ],
    }


try:
    root_agent = build_root_agent()
except RuntimeError:
    root_agent = None
