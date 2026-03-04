from api.schemas.response import FieldResult
from core.config import get_settings

settings = get_settings()


def validate_and_score(
    raw_fields: dict,
    requested_fields: list[str],
) -> dict[str, FieldResult]:
    results: dict[str, FieldResult] = {}

    for field in requested_fields:
        raw = raw_fields.get(field)

        if raw is None or not isinstance(raw, dict):
            results[field] = FieldResult(
                value=None,
                confidence=0.0,
                requires_review=True,
                error="campo ausente na resposta do modelo",
            )
            continue

        value = raw.get("value")
        try:
            confidence = float(raw.get("confidence", 0.0))
            confidence = max(0.0, min(1.0, confidence))
        except (TypeError, ValueError):
            confidence = 0.0

        explanation = raw.get("explanation")
        if explanation is not None:
            explanation = str(explanation).strip() or None

        results[field] = FieldResult(
            value=str(value) if value is not None else None,
            confidence=confidence,
            requires_review=confidence < settings.min_confidence_threshold,
            explanation=explanation,
        )

    return results
