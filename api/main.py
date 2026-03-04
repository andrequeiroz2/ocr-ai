from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from loguru import logger

from api.routers import extract, feedback
from core.config import get_settings
from core.logging_config import setup_logging

setup_logging()

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await _check_ollama()
    yield


async def _check_ollama() -> None:
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{settings.local_ollama_url}/api/tags")
            response.raise_for_status()
    except Exception as exc:
        logger.warning(
            "Ollama não está acessível em {url} — {exc}",
            url=settings.local_ollama_url,
            exc=exc,
        )


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

app.include_router(extract.router)
app.include_router(feedback.router)


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "version": settings.app_version}
