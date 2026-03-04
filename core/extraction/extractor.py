import json
import uuid

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from api.schemas.response import ExtractionResponse, FieldResult
from core.config import get_settings
from core.document.loader import load_document
from core.extraction.validator import validate_and_score
from core.llm.ollama_client import call_ollama
from core.llm.prompt_builder import build_extraction_prompt, build_format_schema
from core.timer import Timer
from db.repository import add_context_to_layout, get_or_create_layout, save_extraction


async def extract(
    fund_number: str,
    document_content: bytes,
    filename: str,
    fields: list[str],
    db: AsyncSession,
    layout_code: str | None = None,
    context: str | None = None,
) -> ExtractionResponse:
    settings = get_settings()
    extraction_id = str(uuid.uuid4())
    ext_id_short = extraction_id[:8]
    prefix = f"[extract:{ext_id_short}] "

    total_timer = Timer()
    log = logger.bind(
        extraction_id=ext_id_short,
        fund=fund_number,
        layout=layout_code or "-",
        fields=len(fields),
    )
    log.info(
        f"{prefix}started | fund={fund_number} layout={layout_code or '-'} fields={len(fields)}",
    )

    raw_text: str | None = None
    field_results: dict[str, FieldResult] = {}
    layout_id: str | None = None
    contexts: list[str] = []

    layout_created = False
    if layout_code:
        t = Timer()
        layout, layout_created = await get_or_create_layout(
            db=db,
            fund_number=fund_number,
            layout_code=layout_code,
            extraction_instructions=context,
        )
        layout_id = str(layout.id)
        if context and not layout_created:
            # Layout já existia: adiciona novo contexto à lista no banco
            added = await add_context_to_layout(db, layout, context)
            if added:
                log.info(f"{prefix}context_added_to_layout")
        # Contexto do banco (layout existente) ou do layout recém-criado com context da request
        contexts = layout.contexts or []
        elapsed = t.elapsed_ms()
        log.info(
            f"{prefix}layout_resolved | elapsed_ms={elapsed} created={layout_created} contexts={len(contexts)}",
            elapsed_ms=elapsed,
            created=layout_created,
            contexts_count=len(contexts),
        )
    elif context:
        contexts = [context]

    # contexts vazio = layout novo sem context OU layout no banco sem contexts cadastrados
    # → prompt_builder usará few-shot (exemplo de formato)
    context_used = "\n\n---\n\n".join(contexts) if contexts else ""

    try:
        t = Timer()
        raw_text, load_method = await load_document(document_content, filename)
        elapsed = t.elapsed_ms()
        log.info(
            f"{prefix}document_loaded | elapsed_ms={elapsed} chars={len(raw_text)} method={load_method}",
            elapsed_ms=elapsed,
            chars=len(raw_text),
            method=load_method,
        )
        if load_method != "native_pdf":
            log.warning(f"{prefix}ocr_fallback | method={load_method}", method=load_method)

        prompt = build_extraction_prompt(
            fields=fields,
            document_text=raw_text,
            contexts=contexts,
        )
        format_schema = build_format_schema(fields)

        t = Timer()
        llm_response = await call_ollama(prompt, format_schema=format_schema)
        elapsed = t.elapsed_ms()
        log.info(
            f"{prefix}llm_called | elapsed_ms={elapsed} model={settings.ollama_model} prompt_chars={len(prompt)}",
            elapsed_ms=elapsed,
            model=settings.ollama_model,
            prompt_chars=len(prompt),
        )

        t = Timer()
        field_results = validate_and_score(llm_response, fields)
        ok = sum(1 for r in field_results.values() if not r.requires_review)
        review = sum(1 for r in field_results.values() if r.requires_review)
        elapsed = t.elapsed_ms()
        log.info(
            f"{prefix}validated | elapsed_ms={elapsed} fields_ok={ok} fields_review={review}",
            elapsed_ms=elapsed,
            fields_ok=ok,
            fields_review=review,
        )
    except json.JSONDecodeError:
        field_results = _all_fields_failed(fields, "resposta do modelo não é JSON válido")
        log.error(f"{prefix}llm_json_invalid")
    except Exception as exc:
        field_results = _all_fields_failed(fields, str(exc))
        log.error(f"{prefix}extraction_failed | exc={exc}", exc=str(exc))
        raise
    finally:
        t = Timer()
        await save_extraction(
            db=db,
            extraction_id=extraction_id,
            fund_number=fund_number,
            layout_id=layout_id,
            document_content=document_content,
            filename=filename,
            context_used=context_used,
            raw_text=raw_text,
            field_results=field_results,
        )
        elapsed = t.elapsed_ms()
        log.info(f"{prefix}persisted | elapsed_ms={elapsed}", elapsed_ms=elapsed)

    total_ms = total_timer.elapsed_ms()
    log.info(f"{prefix}completed | total_ms={total_ms}", total_ms=total_ms)
    return ExtractionResponse(
        extraction_id=extraction_id,
        fund_number=fund_number,
        layout_code=layout_code,
        layout_created=layout_created,
        fields=field_results,
    )




def _all_fields_failed(fields: list[str], error: str) -> dict[str, FieldResult]:
    return {
        field: FieldResult(value=None, confidence=0.0, requires_review=True, error=error)
        for field in fields
    }


