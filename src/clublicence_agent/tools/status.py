from __future__ import annotations

from datetime import date


def assign_license_status(
    missing_result: dict[str, list[str]],
    payment_status: str,
    deadline: str,
    reference_date: date | None = None,
) -> dict[str, str]:
    """Assign a deterministic administrative license status."""

    today = reference_date or date.today()
    deadline_date = date.fromisoformat(deadline)
    days_until_deadline = (deadline_date - today).days

    missing_fields = missing_result.get("missing_fields", [])
    missing_documents = missing_result.get("missing_documents", [])
    unclear_items = missing_result.get("unclear_items", [])
    has_missing_items = bool(missing_fields or missing_documents or unclear_items)
    payment_missing = payment_status in {"pending", "not_received", "unclear"}

    if has_missing_items and days_until_deadline <= 7:
        return {
            "status": "high_priority",
            "label_fr": "Prioritaire",
            "reason": "Le dossier est incomplet et la date limite approche.",
        }

    if missing_fields or unclear_items:
        return {
            "status": "needs_clarification",
            "label_fr": "À clarifier",
            "reason": "Des informations obligatoires sont manquantes ou ambiguës.",
        }

    if missing_documents:
        return {
            "status": "incomplete_waiting_on_player_or_parent",
            "label_fr": "Incomplet - en attente du joueur ou parent",
            "reason": "Un ou plusieurs documents obligatoires sont manquants.",
        }

    if payment_missing:
        return {
            "status": "payment_pending",
            "label_fr": "Paiement en attente",
            "reason": "Le dossier administratif est complet mais le paiement n'est pas confirmé.",
        }

    return {
        "status": "complete_ready_for_review",
        "label_fr": "Complet - prêt pour vérification",
        "reason": "Aucun élément obligatoire ne manque et le paiement est confirmé.",
    }


def recommended_action(status: str) -> str:
    actions = {
        "complete_ready_for_review": "Vérifier le dossier avant validation humaine.",
        "incomplete_waiting_on_player_or_parent": "Envoyer un rappel avec les pièces manquantes.",
        "needs_clarification": "Contacter la famille pour clarifier les informations.",
        "payment_pending": "Envoyer un rappel concernant le paiement.",
        "high_priority": "Envoyer un rappel prioritaire et suivre le dossier rapidement.",
    }
    return actions[status]
