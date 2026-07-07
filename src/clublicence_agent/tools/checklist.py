from __future__ import annotations

from copy import deepcopy
from typing import Any


def get_required_checklist(player: dict[str, Any], checklist_config: dict[str, Any]) -> dict[str, Any]:
    """Return the required fields/documents for one synthetic player.

    This is intentionally deterministic. The future LLM/ADK layer may call this
    tool, but it must not invent the checklist.
    """

    required_fields = deepcopy(checklist_config["required_fields"])
    required_documents = deepcopy(checklist_config["required_documents"])

    if player.get("is_minor"):
        required_fields.extend(deepcopy(checklist_config.get("minor_required_fields", [])))
        required_documents.extend(deepcopy(checklist_config.get("minor_required_documents", [])))

    if player.get("previous_club_transfer"):
        transfer_docs = [
            deepcopy(item)
            for item in checklist_config.get("conditional_documents", [])
            if item.get("condition") == "previous_club_transfer"
        ]
        required_documents.extend(transfer_docs)

    return {
        "label": checklist_config["label"],
        "season": checklist_config["season"],
        "required_fields": required_fields,
        "required_documents": required_documents,
    }


def labels_by_id(checklist: dict[str, Any]) -> dict[str, str]:
    """Build a French label lookup for required fields and documents."""

    items = checklist["required_fields"] + checklist["required_documents"]
    return {item["id"]: item["label_fr"] for item in items}
