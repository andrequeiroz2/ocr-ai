from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas.response import ExtractionResponse
from core.config import get_settings
from core.extraction.extractor import extract
from db.database import get_db

router = APIRouter(prefix="/extract", tags=["extraction"])

settings = get_settings()

ALLOWED_EXTENSIONS = {"pdf", "jpg", "jpeg", "png", "tiff", "tif"}


@router.post("", response_model=ExtractionResponse, status_code=200)
async def extract_fields(
    fund_number: str = Form(..., description="Número do fundo de investimento"),
    fields: str = Form(..., description="Campos a extrair separados por ';'. Ex: PA;Nome empresarial;total"),
    document: UploadFile = File(..., description="Arquivo PDF, JPG, PNG ou TIFF"),
    layout_code: str | None = Form(None, description="Código do layout cadastrado em fund_layouts"),
    context: str | None = Form(None, description="Contexto adicional. Obrigatório se layout_code não for informado"),
    db: AsyncSession = Depends(get_db),
) -> ExtractionResponse:
    content = await document.read()

    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="Arquivo excede o limite de 20 MB")

    filename = document.filename or "document"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail=f"Formato não suportado: {ext!r}")

    fields_list = [f.strip() for f in fields.split(";") if f.strip()]
    if not fields_list:
        raise HTTPException(status_code=422, detail="Informe ao menos um campo em 'fields'")

    if not layout_code and not context:
        raise HTTPException(
            status_code=422,
            detail="Informe 'layout_code' ou 'context'. Ao menos um é obrigatório.",
        )

    try:
        return await extract(
            fund_number=fund_number,
            document_content=content,
            filename=filename,
            fields=fields_list,
            db=db,
            layout_code=layout_code,
            context=context,
        )
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=f"Timeout ao processar documento com IA: {exc}. "
            "Reduza MAX_DOCUMENT_CHARS no .env ou aumente OLLAMA_TIMEOUT_SECONDS.",
        )
