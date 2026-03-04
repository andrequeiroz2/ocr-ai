import hashlib
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Extraction, ExtractionField, Feedback, FundLayout


async def get_layout_by_code(
    db: AsyncSession,
    fund_number: str,
    layout_code: str,
) -> FundLayout | None:
    result = await db.execute(
        select(FundLayout).where(
            FundLayout.fund_number == fund_number,
            FundLayout.layout_code == layout_code,
            FundLayout.is_active.is_(True),
        )
    )
    return result.scalar_one_or_none()


async def get_or_create_layout(
    db: AsyncSession,
    fund_number: str,
    layout_code: str,
    extraction_instructions: str | None = None,
) -> tuple[FundLayout, bool]:
    """Retorna o layout existente ou cria um novo. O bool indica se foi criado."""
    layout = await get_layout_by_code(db, fund_number, layout_code)
    if layout:
        return layout, False

    contexts = [extraction_instructions] if extraction_instructions else []
    layout = FundLayout(
        fund_number=fund_number,
        layout_code=layout_code,
        extraction_instructions=extraction_instructions,
        contexts=contexts,
    )
    db.add(layout)
    await db.flush()
    return layout, True


async def add_context_to_layout(
    db: AsyncSession,
    layout: FundLayout,
    context: str,
) -> bool:
    """
    Adiciona contexto à lista do layout se ainda não existir (evita duplicatas).
    Retorna True se foi adicionado, False se já existia.
    """
    if not context or not context.strip():
        return False
    ctx = context.strip()
    current = layout.contexts or []
    if ctx in current:
        return False
    layout.contexts = current + [ctx]
    await db.flush()
    return True


async def save_extraction(
    db: AsyncSession,
    extraction_id: str,
    fund_number: str,
    layout_id: str | None,
    document_content: bytes,
    filename: str,
    context_used: str,
    raw_text: str | None,
    field_results: dict,
) -> None:
    doc_hash = hashlib.sha256(document_content).hexdigest()
    doc_type = Path(filename).suffix.lower().lstrip(".") or "unknown"

    extraction = Extraction(
        id=uuid.UUID(extraction_id),
        fund_number=fund_number,
        layout_id=uuid.UUID(layout_id) if layout_id else None,
        document_hash=doc_hash,
        document_type=doc_type,
        context_used=context_used,
        raw_text=raw_text,
    )
    db.add(extraction)

    for field_name, result in field_results.items():
        db.add(
            ExtractionField(
                extraction_id=uuid.UUID(extraction_id),
                field_name=field_name,
                value_extracted=result.value,
                confidence=result.confidence,
                requires_review=result.requires_review,
                error=result.error,
                explanation=result.explanation,
            )
        )

    await db.flush()


async def save_feedback(
    db: AsyncSession,
    extraction_id: str,
    corrections: dict[str, str],
) -> None:
    for field_name, corrected_value in corrections.items():
        db.add(
            Feedback(
                extraction_id=uuid.UUID(extraction_id),
                field_name=field_name,
                corrected_value=corrected_value,
            )
        )
    await db.flush()


async def get_extraction(db: AsyncSession, extraction_id: str) -> Extraction | None:
    result = await db.execute(
        select(Extraction).where(Extraction.id == uuid.UUID(extraction_id))
    )
    return result.scalar_one_or_none()
