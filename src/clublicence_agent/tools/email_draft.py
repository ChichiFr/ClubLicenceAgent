from __future__ import annotations

from typing import Any


TONE_OPENINGS = {
    "friendly": "Bonjour",
    "formal": "Madame, Monsieur",
    "urgent": "Bonjour",
}

TONE_CONTEXT = {
    "friendly": "nous avons bien reçu une partie du dossier de licence",
    "formal": "nous vous confirmons la réception partielle du dossier de licence",
    "urgent": "la date limite approche et le dossier de licence reste incomplet",
}


def draft_follow_up_email(
    player: dict[str, Any],
    missing_labels: list[str],
    status: str,
    tone: str = "friendly",
) -> dict[str, str | bool]:
    """Create a French draft email when follow-up is needed."""

    if not missing_labels and status == "complete_ready_for_review":
        return {
            "created": False,
            "sent": False,
            "mode": "draft_only",
            "subject": "",
            "body": "",
            "reason": "Aucun email nécessaire : le dossier est complet.",
        }

    safe_tone = tone if tone in TONE_OPENINGS else "friendly"
    player_name = f"{player['first_name']} {player['last_name']}"
    recipient_name = player.get("parent_or_guardian_name") or player_name
    deadline = player.get("registration_deadline", "la date limite indiquée par le club")

    missing_block = "\n".join(f"- {label}" for label in missing_labels)

    urgency_sentence = ""
    if status == "high_priority" or safe_tone == "urgent":
        urgency_sentence = "\n\nComme la date limite approche, merci de nous envoyer ces éléments dès que possible."

    body = (
        f"{TONE_OPENINGS[safe_tone]},\n\n"
        f"{recipient_name}, {TONE_CONTEXT[safe_tone]} pour {player_name}.\n\n"
        "Pour finaliser le dossier, il nous manque encore :\n"
        f"{missing_block}\n\n"
        f"Merci de nous transmettre ces éléments avant le {deadline}."
        f"{urgency_sentence}\n\n"
        "Sportivement,\n"
        "Le club"
    )

    return {
        "created": True,
        "sent": False,
        "mode": "draft_only",
        "subject": f"Dossier de licence incomplet - {player_name}",
        "body": body,
        "reason": "Un email de suivi est nécessaire car le dossier n'est pas complet.",
    }
