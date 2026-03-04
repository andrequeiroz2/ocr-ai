#!/bin/bash
set -e

echo "[ocr-ai] Aplicando migrations..."
alembic upgrade head

echo "[ocr-ai] Iniciando servidor..."
uvicorn api.main:app --host 0.0.0.0 --port 8080
