# OCR-AI — Versão Mínima (MVP v1.0)

> Ponto de referência do **app funcional mínimo**. Março 2026.  
> Documento consolidado: Logging, Gap de Extração, Alternativas de LLM.

**Referência principal:** `docs/ARCHITECTURE.md`

---

## 1. Status Geral

| Área | Status | Observação |
|------|--------|------------|
| API `/extract` | ✅ Pronto | `fields` separados por `;`, `layout_code` ou `context` obrigatório |
| API `/feedback` | ✅ Pronto | Aplica correções e retorna contagem |
| Layouts dinâmicos | ✅ Pronto | Cria layout automaticamente se `layout_code` não existe |
| Contextos por layout | ✅ Pronto | `contexts` (JSONB) — append de contextos novos |
| Explicação por campo | ✅ Pronto | `explanation` — LLM indica onde encontrou o valor |
| Timeout 504 | ✅ Pronto | `TimeoutError` → retorno 504 com mensagem clara |
| Logging estruturado | ✅ Pronto | Loguru, JSON em `logs/app.log`, timers por etapa |
| Boas práticas LLM | ✅ Pronto | temperature=0, parse robusto, schema dinâmico, few-shot condicional |
| RAG / ChromaDB | ⬜ Pendente | Fase 2 |
| Frontend React | ⬜ Pendente | Fase 3 |

---

## 2. Modelo e Config

| Item | Valor | Arquivo |
|------|-------|---------|
| LLM | `qwen2.5vl:7b` (Ollama) | `.env` → `OLLAMA_MODEL` |
| Alternativa | `nuextract` | `docs/LLM_ALTERNATIVES.md` |
| Truncamento | `3000` chars | `MAX_DOCUMENT_CHARS` |
| Log | `INFO`, dir `logs/` | `LOG_LEVEL`, `LOG_DIR` |

---

## 3. Pipeline de Extração (Etapas Instrumentadas)

```
POST /extract
├── layout_resolved   ← get_or_create_layout()
├── document_loaded   ← load_document() (native_pdf | ocr_pdf | ocr_image)
├── llm_called        ← call_ollama() [gargalo esperado em CPU]
├── validated         ← validate_and_score()
├── persisted         ← save_extraction()
└── completed
```

Logs incluem `elapsed_ms` por etapa e `extraction_id` para correlação.

---

## 4. Contratos Atuais

**Request `/extract`:**
- `fields`: string `"PA;Nome empresarial;total"` (separador `;`)
- `layout_code` **ou** `context`: ao menos um obrigatório
- `layout_created`: `true` quando layout foi criado na hora

**Response por campo:**
- `value`, `confidence`, `requires_review`, `error`, `explanation`

---

## 5. Checklist — Boas Práticas de Extração

| Item | Status |
|------|--------|
| temperature=0 no Ollama | ✅ |
| Parse robusto de JSON (strip markdown) | ✅ |
| Schema dinâmico em `format` | ✅ |
| Schema explícito no prompt | ✅ |
| Few-shot condicional (só sem contexto) | ✅ |
| Aviso de truncamento no prompt | ✅ |
| Regras explícitas: copiar valores exatamente | ✅ |

---

## 6. Checklist — Logging

| Item | Status |
|------|--------|
| loguru em `requirements.txt` | ✅ |
| `LOG_LEVEL`, `LOG_DIR` em config | ✅ |
| `core/logging_config.py` | ✅ |
| `core/timer.py` | ✅ |
| Timers nas 5 etapas + completed | ✅ |
| Volume `./logs:/app/logs` no docker-compose | ✅ |

---

## 7. Alternativas de LLM

| Modelo | Uso recomendado |
|-------|------------------|
| **qwen2.5vl:7b** | Atual — visão, mas app envia texto; estável |
| **nuextract** | Extração especializada, mais leve; contexto 4K |
| **qwen2.5:7b** | Texto apenas, sem custo de visão |
| **phi3:mini** | Rápido em CPU |

Detalhes: `docs/LLM_ALTERNATIVES.md`

---

## 8. Decisões de Negócio

- **CNPJ/CPF:** não validado em código; orientação no contexto do layout.
- **Few-shot:** usado apenas quando não há contexto (banco ou request).
- **Layouts:** criados automaticamente se `layout_code` não existir; novo `context` é append na lista.

---

## 9. Docs Originais (Referência)

| Doc | Conteúdo condensado em |
|-----|-------------------------|
| `EXTRACTION_GAP_ANALYSIS.md` | Secção 5 |
| `LOGGING.md` | Secções 3 e 6 |
| `LLM_ALTERNATIVES.md` | Secção 7 |
