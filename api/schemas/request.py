from pydantic import BaseModel, Field


class FeedbackCorrection(BaseModel):
    correct_value: str


class FeedbackRequest(BaseModel):
    extraction_id: str = Field(..., description="UUID da extração a ser corrigida")
    corrections: dict[str, FeedbackCorrection] = Field(
        ..., description="Mapa de campo → valor correto"
    )
