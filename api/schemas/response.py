from pydantic import BaseModel


class FieldResult(BaseModel):
    value: str | None = None
    confidence: float
    requires_review: bool = False
    error: str | None = None
    explanation: str | None = None


class ExtractionResponse(BaseModel):
    extraction_id: str
    fund_number: str
    layout_code: str | None = None
    layout_created: bool = False
    fields: dict[str, FieldResult]


class FeedbackResponse(BaseModel):
    extraction_id: str
    corrections_applied: int
    message: str
