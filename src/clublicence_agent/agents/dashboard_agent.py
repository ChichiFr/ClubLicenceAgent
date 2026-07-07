from __future__ import annotations

from datetime import date
from typing import Any

from clublicence_agent.workflow import load_checklist_config, load_players, run_license_workflow


DASHBOARD_AGENT_INSTRUCTION = """
You are DashboardAgent.

Your job is to prepare club-level dashboard counts and action queues from
validated synthetic workflow results.
When running in a SequentialAgent, use your dashboard summary tool to prepare
the final club overview.

Rules:
- Use only synthetic demo player data.
- Do not change player data, payment status, received documents, or deadlines.
- Do not send emails.
- Do not assign new status values; use deterministic workflow status output.
- Return structured dashboard counts and per-player action rows.
"""


def prepare_dashboard_summary() -> dict[str, Any]:
    """Prepare deterministic dashboard counts and action rows for all players."""

    players = load_players()
    checklist_config = load_checklist_config()
    results = [
        run_license_workflow(player, checklist_config, reference_date=date(2026, 6, 25))
        for player in players
    ]

    complete_count = sum(
        1 for result in results if result["license_status"]["status"] == "complete_ready_for_review"
    )
    draft_count = sum(1 for result in results if result["email_draft"]["created"])
    missing_payment_count = sum(
        1 for result in results if result["player"]["payment_status"] in {"pending", "not_received", "unclear"}
    )
    urgent_count = sum(1 for result in results if result["license_status"]["status"] == "high_priority")
    needs_human_review_count = draft_count + complete_count

    action_queue = [
        {
            "player_id": result["player"]["player_id"],
            "player_name": f"{result['player']['first_name']} {result['player']['last_name']}",
            "license_status": result["license_status"]["status"],
            "missing_items": result["missing_labels"],
            "recommended_action": result["recommended_action"],
            "email_draft_ready": result["email_draft"]["created"],
        }
        for result in results
    ]

    return {
        "ok": True,
        "agent": "DashboardAgent",
        "summary_counts": {
            "total_player_files": len(results),
            "complete_files": complete_count,
            "incomplete_files": len(results) - complete_count,
            "missing_payment": missing_payment_count,
            "needs_human_review": needs_human_review_count,
            "urgent_files": urgent_count,
            "draft_emails_ready_for_review": draft_count,
        },
        "action_queue": action_queue,
        "activity_events": [
            "DashboardAgent loaded synthetic player files.",
            "DashboardAgent prepared deterministic workflow results for all players.",
            "DashboardAgent calculated club-level dashboard counts.",
            "DashboardAgent prepared per-player action rows.",
        ],
    }


def build_dashboard_agent() -> Any:
    """Create the ADK dashboard agent when google-adk is installed."""

    try:
        from google.adk import Agent
    except ImportError as exc:
        raise RuntimeError(
            "Google ADK is not installed. Install it before running the ADK agent layer."
        ) from exc

    return Agent(
        name="DashboardAgent",
        model="gemini-flash-latest",
        description="Agent that prepares dashboard counts and action queues.",
        instruction=DASHBOARD_AGENT_INSTRUCTION,
        tools=[prepare_dashboard_summary],
        output_key="dashboard_result",
    )


try:
    dashboard_agent = build_dashboard_agent()
except RuntimeError:
    dashboard_agent = None
