# OCR-AI — Phase 1 (MVP)

Intelligent extraction service for financial documents using local AI.

---

## Prerequisites

- Docker and Docker Compose installed
- At least 8 GB RAM available for the Ollama container

---

## Setup

```bash
# 1. Copy the environment file
cp .env.example .env

# 2. Adjust variables in .env (especially POSTGRES_PASSWORD and LOCAL_OLLAMA_URL)
```

---

## Running the Environment

```bash
# Build and start all services
docker compose up --build -d

# Check API logs
docker compose logs -f fastapi
```

---

## Downloading the LLM Model

On first run, the model must be pulled in the Ollama container:

```bash
docker compose exec ollama ollama pull qwen2.5vl:7b
```

> The model is downloaded once and persists in the `ollama_models` volume.  
> Override via `OLLAMA_MODEL` in `.env` (e.g. `nuextract`).

---

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/extract` | Extract fields from a document |
| `POST` | `/feedback` | Submit corrections for an extraction |
| `GET` | `/health` | API status |
| `GET` | `/docs` | Swagger UI (interactive docs) |

---

## Usage Example

```bash
curl -X POST http://localhost:8080/extract \
  -F "fund_number=123" \
  -F "fields=cpf;numero_nota;valor_total" \
  -F "context=Nota de corretagem. CPF after 'CPF/CNPJ:'. Nota number after 'Nota nº'. Total after 'Valor Líquido'." \
  -F "document=@nota_corretagem.pdf"
```

**With `layout_code` (instead of or in addition to `context`):**
```bash
curl -X POST http://localhost:8080/extract \
  -F "fund_number=123" \
  -F "fields=cpf;numero_nota;valor_total" \
  -F "layout_code=NOTA_CORRETAGEM_V1" \
  -F "document=@nota_corretagem.pdf"
```

> At least one of `layout_code` or `context` is required. `fields` uses `;` as separator.

**Response:**
```json
{
  "extraction_id": "550e8400-e29b-41d4-a716-446655440000",
  "fund_number": "123",
  "layout_code": "NOTA_CORRETAGEM_V1",
  "layout_created": false,
  "fields": {
    "cpf": {
      "value": "123.456.789-00",
      "confidence": 0.97,
      "requires_review": false,
      "error": null,
      "explanation": "Table Contribuinte, column CPF"
    },
    "numero_nota": {
      "value": "45821",
      "confidence": 0.91,
      "requires_review": false,
      "error": null,
      "explanation": "Header row"
    },
    "valor_total": {
      "value": "R$ 1.234,56",
      "confidence": 0.88,
      "requires_review": false,
      "error": null,
      "explanation": "Footer, Valor Líquido"
    }
  }
}
```

**Accepted formats:** PDF, JPG, PNG, TIFF. Max size: 20 MB. Timeouts return `504 Gateway Timeout`.

---

## Submitting Feedback (Corrections)

```bash
curl -X POST http://localhost:8080/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "extraction_id": "550e8400-e29b-41d4-a716-446655440000",
    "corrections": {
      "numero_nota": { "correct_value": "45822" }
    }
  }'
```

---

## Further Documentation

- `docs/ARCHITECTURE.md` — Architecture and contracts
- `docs/MVP_v1.0.md` — MVP status and checklists
