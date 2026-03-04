import json
import re

import httpx

from core.config import get_settings

settings = get_settings()

_SYSTEM_PROMPT = (
    "Você é um extrator de dados. Sua ÚNICA função: localizar no documento e copiar valores EXATAMENTE como aparecem, sem alterar formatação. "
    "NUNCA calcule, some, subtraia ou derive valores — extraia apenas o que está escrito. "
    "Responda APENAS com JSON válido, sem texto adicional, sem markdown."
)


def _parse_json_from_response(content: str) -> dict:
    """Extrai e parseia JSON da resposta, removendo markdown (```json ... ```) se presente."""
    text = content.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        text = match.group(1).strip()
    return json.loads(text)


async def call_ollama(prompt: str, format_schema: dict | None = None) -> dict:
    format_param = format_schema if format_schema else "json"
    payload = {
        "model": settings.ollama_model,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "format": format_param,
        "options": {"temperature": 0},
    }

    timeout = httpx.Timeout(
        connect=10.0,
        read=float(settings.ollama_timeout_seconds),
        write=10.0,
        pool=5.0,
    )

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{settings.local_ollama_url}/api/chat",
                json=payload,
            )
            response.raise_for_status()
    except httpx.ReadTimeout:
        raise TimeoutError(
            f"Ollama não respondeu em {settings.ollama_timeout_seconds}s. "
            "Considere aumentar OLLAMA_TIMEOUT_SECONDS no .env."
        )

    content = response.json()["message"]["content"]
    return _parse_json_from_response(content)
