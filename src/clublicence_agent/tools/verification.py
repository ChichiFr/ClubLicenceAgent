from __future__ import annotations

from typing import Any


FIELD_VALUE_KEYS = {
    "identity_info": ("first_name", "last_name"),
    "date_of_birth": ("date_of_birth",),
    "contact_info": ("contact_email", "contact_phone"),
    "age_category": ("age_category",),
    "parent_guardian_info": ("parent_or_guardian_name",),
}


def validate_player_file(player: dict[str, Any], checklist: dict[str, Any]) -> dict[str, list[str]]:
    """Check required fields against both received markers and actual values."""

    received = set(player.get("received_documents", []))
    missing_fields: list[str] = []

    for field in checklist["required_fields"]:
        field_id = field["id"]
        expected_keys = FIELD_VALUE_KEYS.get(field_id, (field_id,))
        has_values = all(bool(str(player.get(key, "")).strip()) for key in expected_keys)
        has_received_marker = field_id in received

        if not has_values or not has_received_marker:
            missing_fields.append(field_id)

    return {"missing_fields": missing_fields}


def detect_missing_items(
    checklist: dict[str, Any],
    player: dict[str, Any],
) -> dict[str, list[str]]:
    """Compare required checklist items with the synthetic player file."""

    received = set(player.get("received_documents", []))
    field_result = validate_player_file(player, checklist)

    missing_documents = [
        item["id"]
        for item in checklist["required_documents"]
        if item["id"] not in received
    ]

    unclear_items: list[str] = []
    if player.get("payment_status") == "unclear":
        unclear_items.append("payment_status")

    return {
        "missing_fields": field_result["missing_fields"],
        "missing_documents": missing_documents,
        "unclear_items": unclear_items,
    }


def has_any_missing_or_unclear(missing_result: dict[str, list[str]]) -> bool:
    return any(missing_result.get(key) for key in ("missing_fields", "missing_documents", "unclear_items"))
