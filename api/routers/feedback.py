from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas.request import FeedbackRequest
from api.schemas.response import FeedbackResponse
from db.database import get_db
from db.repository import get_extraction, save_feedback

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post("", response_model=FeedbackResponse, status_code=200)
async def submit_feedback(
    body: FeedbackRequest,
    db: AsyncSession = Depends(get_db),
) -> FeedbackResponse:
    extraction = await get_extraction(db, body.extraction_id)
    if extraction is None:
        raise HTTPException(status_code=404, detail="Extração não encontrada")

    corrections = {field: data.correct_value for field, data in body.corrections.items()}
    await save_feedback(db=db, extraction_id=body.extraction_id, corrections=corrections)

    return FeedbackResponse(
        extraction_id=body.extraction_id,
        corrections_applied=len(corrections),
        message="Feedback registrado com sucesso",
    )
