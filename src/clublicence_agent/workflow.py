from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from clublicence_agent.tools.checklist import get_required_checklist, labels_by_id
from clublicence_agent.tools.email_draft import draft_follow_up_email
from clublicence_agent.tools.status import assign_license_status, recommended_action
from clublicence_agent.tools.verification import detect_missing_items


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_players() -> list[dict[str, Any]]:
    return load_json(DATA_DIR / "players.json")


def load_checklist_config() -> dict[str, Any]:
    return load_json(DATA_DIR / "checklist.json")


def run_license_workflow(
    player: dict[str, Any],
    checklist_config: dict[str, Any],
    tone: str = "friendly",
    reference_date: date | None = None,
) -> dict[str, Any]:
    """Run the complete deterministic MVP workflow for one player."""

    player_name = f"{player['first_name']} {player['last_name']}"
    checklist = get_required_checklist(player, checklist_config)
    missing_result = detect_missing_items(checklist, player)
    status_result = assign_license_status(
        missing_result=missing_result,
        payment_status=player["payment_status"],
        deadline=player["registration_deadline"],
        reference_date=reference_date,
    )

    label_lookup = labels_by_id(checklist)
    missing_labels = [
        label_lookup.get(item_id, item_id)
        for item_id in missing_result["missing_fields"] + missing_result["missing_documents"]
    ]
    if player["payment_status"] in {"pending", "not_received", "unclear"}:
        missing_labels.append("paiement confirmé")
    if "payment_status" in missing_result["unclear_items"]:
        missing_labels.append("clarification du statut de paiement")

    email_draft = draft_follow_up_email(
        player=player,
        missing_labels=missing_labels,
        status=status_result["status"],
        tone=tone,
    )
    missing_count = (
        len(missing_result["missing_fields"])
        + len(missing_result["missing_documents"])
        + len(missing_result["unclear_items"])
    )
    if player["payment_status"] in {"pending", "not_received", "unclear"}:
        missing_count += 1

    activity_events = [
        f"Intake checked the synthetic player file for {player_name}.",
        f"Checklist selected: {checklist['label']}.",
        f"Verification compared received items with the checklist and found {missing_count} issue(s).",
        f"Status assigned: {status_result['status']}.",
        (
            "French follow-up email draft created for administrator review."
            if email_draft["created"]
            else "No email draft created because the file is complete."
        ),
        "Dashboard update prepared for the club overview.",
    ]

    return {
        "player": player,
        "checklist": checklist,
        "missing_result": missing_result,
        "missing_labels": missing_labels,
        "license_status": status_result,
        "recommended_action": recommended_action(status_result["status"]),
        "email_draft": email_draft,
        "activity_events": activity_events,
    }
