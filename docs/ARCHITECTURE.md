# OCR-AI — Documento de Arquitetura

> Versão: 1.0  
> Última atualização: Março 2026  
> Status: **MVP funcional** — aplicação mínima em uso

> **Referência:** `docs/MVP_v1.0.md` consolida o estado da versão mínima e checklists.

---

## 1. Contexto e Problema

O sistema atual é uma API .NET que recebe documentos PDF de fundos de investimento, aplica OCR via biblioteca dedicada e extrai dados por meio de expressões regulares (regex). Cada fundo possui um número identificador e um modelo de documento com seu próprio conjunto de regras de extração (layouts).

**Fragilidades do modelo atual:**

- Qualquer alteração no leiaute do documento quebra a extração
- Documentos novos exigem intervenção manual de um analista para criação ou ajuste de layouts
- O sistema cresce linearmente em complexidade a cada novo fundo ou variação de documento
- Não há rastreabilidade de acurácia nem mecanismo de aprendizado com as correções

---

## 2. Objetivo

Construir uma aplicação independente (fase de testes) que:

1. Receba um **PDF ou imagem**, o **número do fundo**, a **lista de campos** a extrair e um **contexto** descrevendo o que buscar
2. Localize e extraia esses campos usando **IA local**
3. Retorne um **JSON estruturado** com os valores encontrados e seus respectivos índices de confiança
4. Persista toda extração no banco de dados para construção progressiva de base de conhecimento

A aplicação funcionará de forma **independente** até atingir nível de confiabilidade suficiente para integração com o sistema .NET legado.

---

## 3. Requisitos Não-Negociáveis

| # | Requisito | Detalhamento |
|---|-----------|--------------|
| R1 | **IA gratuita** | Somente modelos open-source, sem custos de API ou licença |
| R2 | **Execução 100% local** | Nenhum dado, documento ou metadado pode trafegar fora da rede interna |
| R3 | **Sem chamadas externas** | É proibido qualquer request a APIs externas (OpenAI, Anthropic, Google, etc.) |
| R4 | **Contexto de negócio injetável** | O sistema aceita contexto descritivo por requisição e via base de conhecimento |
| R5 | **Rastreabilidade de acurácia** | Toda extração deve ser persistida para cálculo de acerto/erro por fundo e campo |
| R6 | **Inferência de tipo desconhecido** | Futuramente, documentos sem contexto devem ser classificados por similaridade via RAG |

---

## 4. Decisões Técnicas Tomadas

| Ponto | Decisão |
|-------|---------|
| Modelo LLM | `qwen2.5vl:7b` via Ollama — CPU only, sem GPU. |
| Execução | Todos os serviços em Docker via `docker-compose` |
| Autenticação | Sem autenticação — rede interna confiável |
| Campos de extração | Lista livre de strings enviada na requisição |
| Contexto | Texto descritivo enviado pelo caller — substituirá RAG no MVP |
| Formatos aceitos | PDF, JPG, PNG, TIFF (incluindo TIFF multipáginas) |
| Limite de upload | 20 MB por documento |
| Dashboard de métricas | Interface web dedicada em **React** (Fase 3) |
| Alertas automáticos | Não implementado |
| Ingestão de legados | Fora do escopo — base de conhecimento cresce via uso |

---

## 5. Fases de Implantação

| Fase | Descrição | Critério de Conclusão | Status |
|------|-----------|----------------------|--------|
| **1 — MVP** | API recebe `fund_number` + `document` + `fields` + `context`/`layout_code`, extrai e persiste | Extrair campos com confiança usando contexto do layout | ✅ **Funcional** |
| **2 — Aprendizado** | Histórico persistido alimenta RAG — `context` começa a ser inferido automaticamente | Acurácia ≥ 80% sem passar contexto manual | Pendente |
| **3 — Frontend** | Dashboard React de métricas + interface de revisão e feedback para analistas | Analistas usando revisão ativa | Pendente |
| **4 — Integração .NET** | Serviço Python exposto internamente para o sistema legado | Acurácia ≥ 90% em produção simulada | Pendente |
| **5 — Substituição** | Descomissionamento progressivo dos layouts regex | Todos os fundos migrados | Pendente |

---

## 6. Arquitetura — Fase 1 (MVP)

### 6.1 Visão Geral

```
┌──────────────────────────────────────────────────────────────────┐
│                        API Gateway (FastAPI)                      │
│   POST /extract  →  fund_number + document + fields + context    │
│   POST /feedback →  correções do analista                        │
└────────────────────────────┬─────────────────────────────────────┘
                             │
               ┌─────────────▼──────────────┐
               │     Document Processor      │
               │  1. PyMuPDF (texto nativo)  │
               │  2. PaddleOCR (fallback OCR)│
               │  3. TIFF multipáginas       │
               └─────────────┬──────────────┘
                             │
               ┌─────────────▼──────────────┐
               │  LLM Extractor (Ollama CPU) │
               │  - qwen2.5vl:7b            │
               │  - Prompt com context       │
               │    passado pelo caller      │
               │  - Extração dos fields      │
               └─────────────┬──────────────┘
                             │
               ┌─────────────▼──────────────┐
               │   Validator & Scorer        │
               │  - Valida formatos          │
               │  - Score de confiança       │
               │  - Persiste no PostgreSQL   │
               └─────────────┬──────────────┘
                             │
               ┌─────────────▼──────────────┐
               │    Response Builder         │
               │  { campo, valor, confiança }│
               └────────────────────────────┘
```

### 6.2 Evolução para Fase 2

Na Fase 2, o ChromaDB é adicionado entre o Document Processor e o LLM. O histórico de extrações persistido no PostgreSQL é indexado como embeddings, e o `context` passa a ser **recuperado automaticamente** por similaridade — em vez de ser obrigatoriamente enviado pelo caller.

```
Document Processor
       │
       ▼
 Knowledge Retriever  ← ChromaDB alimentado pelo histórico do Postgres
       │
       ▼
 LLM Extractor        ← contexto injetado automaticamente via RAG
```

---

## 7. Stack Tecnológica

| Camada | Fase 1 | Fase 2+ |
|--------|--------|---------|
| Frontend | — | React + Vite |
| API | FastAPI (Python) | FastAPI (Python) |
| OCR nativo | PyMuPDF | PyMuPDF |
| OCR imagem/scan | PaddleOCR | PaddleOCR |
| LLM | Ollama + `qwen2.5vl:7b` (CPU) | Ollama + `qwen2.5vl:7b` (CPU) |
| RAG | — (context via request) | LangChain + ChromaDB |
| Banco de dados | PostgreSQL + Alembic | PostgreSQL + Alembic |
| Containerização | Docker Compose | Docker Compose |

---

## 8. Infraestrutura — Docker Compose

### Fase 1

```
┌─────────────────────────────────────────────┐
│              docker-compose (Fase 1)         │
│                                              │
│  ┌──────────────┐  ┌──────────────────────┐ │
│  │   ollama     │  │      postgres        │ │
│  │  :11434      │  │      :5432           │ │
│  │  qwen2.5vl:7b│  │      local vol       │ │
│  └──────────────┘  └──────────────────────┘ │
│                                              │
│  ┌──────────────────────────────────────┐   │
│  │            fastapi  :8080            │   │
│  └──────────────────────────────────────┘   │
└─────────────────────────────────────────────┘
```

### Fase 2+ (ChromaDB e Frontend adicionados)

```
┌─────────────────────────────────────────────────────────┐
│                    docker-compose (Fase 2+)              │
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────┐ │
│  │   ollama     │  │  chromadb    │  │  postgres     │ │
│  │  :11434      │  │  :8000       │  │  :5432        │ │
│  └──────────────┘  └──────────────┘  └───────────────┘ │
│                                                          │
│  ┌──────────────┐  ┌──────────────────────────────────┐ │
│  │   fastapi    │  │      frontend React  :3000        │ │
│  │  :8080       │  └──────────────────────────────────┘ │
│  └──────────────┘                                        │
└─────────────────────────────────────────────────────────┘
```

**Volumes persistentes:**
- `postgres_data` → dados do PostgreSQL
- `chromadb_data` → embeddings (Fase 2+)
- `ollama_models` → modelos baixados (evita re-download)

**Rede:** todos os containers comunicam via rede interna `ocr-network`. Apenas `fastapi` (`:8080`) e `frontend` (`:3000`) são expostos ao host.

---

## 9. Formatos de Documento Suportados

| Formato | Estratégia |
|---------|-----------------------------|
| `.pdf` (digital) | PyMuPDF — extração de texto nativo |
| `.pdf` (escaneado) | pdf2image → PaddleOCR por página |
| `.jpg` / `.jpeg` | PaddleOCR direto |
| `.png` | PaddleOCR direto |
| `.tiff` / `.tif` | Pillow → PaddleOCR por página |

**Regra de fallback para PDFs:**
1. PyMuPDF tenta extração nativa
2. Se texto extraído tiver menos de 50 caracteres úteis → PaddleOCR (PDF escaneado)

**Limite de upload:** `20 MB`. Retorna HTTP `413` se excedido.

---

## 10. Estrutura do Projeto

```
ocr-ai/
├── frontend/                   # React + Vite (Fase 3)
│   ├── src/
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx   # métricas gerais
│   │   │   ├── Extractions.tsx # lista de extrações
│   │   │   └── Review.tsx      # revisão e feedback
│   │   └── components/
│   ├── package.json
│   └── Dockerfile
├── api/
│   ├── routers/
│   │   ├── extract.py          # POST /extract
│   │   ├── feedback.py         # POST /feedback
│   │   └── metrics.py          # GET /metrics (Fase 3)
│   ├── schemas/
│   │   ├── request.py
│   │   └── response.py
│   └── main.py
├── core/
│   ├── document/
│   │   ├── loader.py           # roteamento por formato
│   │   └── ocr.py              # PaddleOCR + fallback
│   ├── llm/
│   │   ├── ollama_client.py    # cliente Ollama local
│   │   └── prompt_builder.py   # monta prompt com context
│   ├── rag/                    # Fase 2+
│   │   ├── knowledge_base.py
│   │   └── indexer.py
│   └── extraction/
│       ├── extractor.py        # orquestrador principal
│       └── validator.py        # validação + score
├── db/
│   ├── models.py               # SQLAlchemy ORM
│   ├── repository.py
│   └── migrations/             # Alembic
├── scripts/
├── tests/
├── docs/
│   ├── ARCHITECTURE.md    ← documento principal
│   └── MVP_v1.0.md       ← versão mínima consolidada (checklists, status)
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## 11. Contratos de API

### `POST /extract`

**Content-Type:** `multipart/form-data`  
**Limite:** 20 MB. Formatos: `pdf`, `jpg`, `jpeg`, `png`, `tiff`.

**Request:**
```
fund_number  : "123"                              ← obrigatório
document     : <arquivo binário>                  ← obrigatório
fields       : "cpf;numero_nota;hash"             ← obrigatório, separado por ";"
layout_code  : "NOTA_CORRETAGEM_V1"               ← opcional*
context      : "Contexto adicional..."            ← opcional*
```

> \* Ao menos um entre `layout_code` e `context` é obrigatório.
> - **`layout_code` informado** → API busca `contexts` em `fund_layouts`. Se não existir, cria layout usando `context` como primeiro item.
> - **`layout_code` + `context`** → novo contexto é adicionado à lista do layout no banco.
> - **Só `context`** → usado diretamente na extração (não persiste em layout).

**Códigos de erro:** `504 Gateway Timeout` quando o LLM não responde no tempo limite (mensagem clara para retry).

**Response:**
```json
{
  "extraction_id": "uuid",
  "fund_number": "123",
  "layout_code": "NOTA_CORRETAGEM_V1",
  "layout_created": false,
  "fields": {
    "cpf": { "value": "123.456.789-00", "confidence": 0.97, "requires_review": false, "error": null, "explanation": "Tabela Contribuinte, coluna CPF" },
    "numero_nota": { "value": "45821", "confidence": 0.91, "requires_review": false, "error": null, "explanation": "Cabeçalho do recibo" }
  }
}
```

### `POST /feedback`

**Request:**
```json
{
  "extraction_id": "uuid",
  "corrections": {
    "numero_nota": { "correct_value": "45822" }
  }
}
```

### `GET /metrics` *(Fase 3)*

**Query params opcionais:** `fund_number`, `field`, `from_date`, `to_date`

**Response:**
```json
{
  "period": { "from": "2026-01-01", "to": "2026-03-01" },
  "global_accuracy": 0.93,
  "by_fund": {
    "123": { "accuracy": 0.94, "total_extractions": 1200 }
  },
  "by_field": {
    "cpf":         { "accuracy": 0.98 },
    "numero_nota": { "accuracy": 0.91 }
  }
}
```

---

## 12. Modelo de Persistência (PostgreSQL)

Todo dado gerado deve ser persistido para construir a base de conhecimento progressivamente.

**Tabelas principais:**

```
fund_layouts
├── id                       UUID PK
├── fund_number              VARCHAR  ← número do fundo
├── layout_code              VARCHAR  ← código do layout
├── description              TEXT
├── extraction_instructions  TEXT     ← legado
├── contexts                 JSONB    ← lista de contextos (fonte primária de orientação)
├── is_active                BOOLEAN
├── created_at               TIMESTAMP

extractions
├── id               UUID PK
├── fund_number      VARCHAR
├── layout_id        UUID FK → fund_layouts  ← layout identificado (nullable)
├── document_hash    VARCHAR        ← hash do arquivo recebido
├── document_type    VARCHAR        ← pdf / jpg / png / tiff
├── context_used     TEXT           ← contexto enviado ou inferido
├── raw_text         TEXT           ← texto extraído pelo OCR
├── created_at       TIMESTAMP

extraction_fields
├── id               UUID PK
├── extraction_id    UUID FK → extractions
├── field_name       VARCHAR
├── value_extracted  TEXT
├── confidence       FLOAT
├── requires_review  BOOLEAN
├── error            TEXT
├── explanation      TEXT    ← onde/como o LLM encontrou o valor

feedbacks
├── id               UUID PK
├── extraction_id    UUID FK → extractions
├── field_name       VARCHAR
├── corrected_value  TEXT
├── created_at       TIMESTAMP
```

---

## 13. Regras de Negócio Imperativas

### Qualidade de Código

- A API **DEVE** ser simples e eficiente — sem abstrações desnecessárias, sem over-engineering
- **OBRIGATÓRIO** seguir estritamente a documentação oficial de cada biblioteca utilizada
- **OBRIGATÓRIO** observar a versão das libs declaradas no `requirements.txt` — não usar APIs ou parâmetros descontinuados
- **OBRIGATÓRIO** usar **Pydantic** para todo mapeamento e validação de dados recebidos — nenhum dado de entrada é consumido sem passar por um schema Pydantic
- Toda variável de ambiente **DEVE** residir no arquivo `.env` — proibido valores hardcoded no código
- O `.env` **NUNCA** deve ser commitado — apenas `.env.example` com os nomes das variáveis sem valores

### Confidencialidade

- **PROIBIDO** qualquer chamada HTTP/HTTPS para endpoints externos
- **PROIBIDO** logar conteúdo de documentos em sistemas externos
- **OBRIGATÓRIO** LLM via Ollama local (CPU)
- **OBRIGATÓRIO** PostgreSQL em volume Docker local
- Todo dado permanece dentro do perímetro da rede interna

### Qualidade de Extração

- Toda resposta **DEVE** conter `confidence` por campo
- `confidence < 0.70` → `requires_review: true`
- Falha de extração → `value: null` + campo `error` descritivo, nunca silenciar
- Arquivo > 20 MB → HTTP `413` antes de qualquer processamento

### Rastreabilidade

- **TODA** extração persiste no PostgreSQL, independente de sucesso ou falha
- `extraction_id` **DEVE** estar em todas as respostas
- Feedbacks **DEVEM** ser persistidos e futuramente alimentar o RAG

### Evolução

- Novos fundos ou documentos **NÃO DEVEM** requerer alteração de código
- Novos campos **NÃO DEVEM** requerer re-treinamento
- Integração com .NET **SÓ DEVE** ocorrer após acurácia ≥ 90% em testes
