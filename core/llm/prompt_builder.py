from core.config import get_settings

settings = get_settings()


def _build_format_example(fields: list[str]) -> str:
    """
    Exemplo de formato JSON usando os campos solicitados.
    Chamado apenas quando não há contexto no banco nem na requisição.
    Ensina a estrutura da resposta — o contexto (layout) é sempre preferido quando existe.
    """
    if not fields:
        return ""
    example_pairs = [f'"{f}": {{"value": "<valor ou null>", "confidence": 0.9, "explanation": "<onde encontrou>"}}' for f in fields]
    return f"\n<EXEMPLO DE FORMATO>\n{{\n  " + ",\n  ".join(example_pairs) + "\n}}\n</EXEMPLO>\n"


def build_format_schema(fields: list[str]) -> dict:
    """Monta o schema JSON para a API Ollama (format parameter)."""
    properties = {}
    for field in fields:
        properties[field] = {
            "type": "object",
            "properties": {
                "value": {"type": "string"},
                "confidence": {"type": "number"},
                "explanation": {"type": "string"},
            },
        }
    return {"type": "object", "properties": properties}


def build_extraction_prompt(
    fields: list[str],
    document_text: str,
    contexts: list[str],
) -> str:
    """
    Constrói o prompt. contexts vem do banco (layout.contexts) ou da requisição.
    Few-shot só quando não há contexto em nenhuma fonte — layout no banco tem prioridade.
    """
    max_chars = settings.max_document_chars
    truncated_text = document_text[:max_chars]
    was_truncated = len(document_text) > max_chars

    fields_schema = "\n".join(
        f'  "{field}": {{"value": <valor ou null>, "confidence": <0.0 a 1.0>, "explanation": "<onde encontrou>"}}'
        for field in fields
    )

    context_block = _build_context_block(contexts)
    truncation_note = (
        "\n[O documento foi truncado. Extraia apenas do texto acima.]\n"
        if was_truncated
        else ""
    )
    # Few-shot só quando não há contexto (banco ou request); layout no banco é a fonte preferida
    has_context = bool(contexts)
    format_example = _build_format_example(fields) if not has_context else ""

    return f"""{context_block}

{format_example}
[TEXTO DO DOCUMENTO]
{truncated_text}{truncation_note}

[REGRAS]
- Extraia valores EXATAMENTE como no documento, sem alterar formatação. NÃO calcule, some ou derive.
- Se não encontrar: value=null.
- Para "total": extraia apenas se estiver explícito no texto.

[RESPOSTA ESPERADA — JSON]
{{
{fields_schema}
}}"""


def _build_context_block(contexts: list[str]) -> str:
    parts = [ctx.strip() for ctx in contexts if ctx and ctx.strip()]
    if not parts:
        return "[CONTEXTO]\nDocumento financeiro. Extraia os campos solicitados."
    return "[INSTRUÇÕES DE EXTRAÇÃO]\n\n" + "\n\n---\n\n".join(parts)
