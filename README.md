# Support Ticket ETL & RAG Pipeline

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20%2B%20pgvector-336791?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Gemini](https://img.shields.io/badge/Google-Gemini%202.5%20Flash-4285F4?logo=google&logoColor=white)

An end-to-end **Data & AI Engineering** pipeline that ingests daily customer support tickets, scrubs personally identifiable information (PII), stores structured metadata alongside 384-dimensional vector embeddings in **PostgreSQL (`pgvector`)**, and serves cited bug summaries through a **FastAPI + Gemini RAG** API.

---

## Architecture

```mermaid
flowchart LR
    Client["Engineer / Curl / Cron"]

    subgraph API["Docker Container: support_rag_api (FastAPI)"]
        Router["src/api.py<br/>/health | /ingest | /ask"]
        Pipeline["src/pipeline.py<br/>ETL Orchestrator"]
        Scrubber["src/scrubber.py<br/>PII Firewall"]
        Embedder["all-MiniLM-L6-v2<br/>384-dim Embeddings"]
    end

    subgraph DB["Docker Container: support_pgvector"]
        PG[("PostgreSQL 16 + pgvector<br/>support_tickets (HNSW index)")]
    end

    SupportAPI["Support Ticket API<br/>(Source Data)"]
    Gemini["Gemini 2.5 Flash API<br/>(Grounded Synthesis)"]

    Client -- "POST /ingest" --> Router
    Router --> Pipeline
    Pipeline --> SupportAPI
    Pipeline --> Scrubber --> Embedder --> PG

    Client -- "POST /ask" --> Router
    Router --> Embedder
    Router -- "Cosine Top-K Search" --> PG
    Router -- "Prompt + Scrubbed Tickets" --> Gemini
```

### How It Works
* **Write Path (`POST /ingest`):** Extracts tickets $\rightarrow$ masks emails, phone numbers, and IPv4 addresses in `src/scrubber.py` $\rightarrow$ generates 384-dim vectors with `all-MiniLM-L6-v2` $\rightarrow$ runs an idempotent `ON CONFLICT DO UPDATE` upsert into PostgreSQL.
* **Read Path (`POST /ask`):** Embeds the engineer's question $\rightarrow$ retrieves the `top_k` closest tickets using `pgvector` cosine distance (`<=>`) and an HNSW index $\rightarrow$ passes only scrubbed tickets to **Gemini 2.5 Flash** to generate a cited answer.

---

## Project Structure

```text
support-ticket-rag/
├── .env.example          # Environment variable template
├── .gitignore            # Keeps .env and cache files out of Git
├── docker-compose.yml    # Orchestrates PostgreSQL (pgvector) + FastAPI
├── Dockerfile            # Packages Python app + preloads embedding model
├── requirements.txt      # Python dependencies
├── sql/
│   └── init.sql          # Enables pgvector, creates table & HNSW index
├── src/
│   ├── __init__.py
│   ├── api.py            # FastAPI endpoints (/health, /ingest, /ask)
│   ├── config.py         # Centralized .env configuration loader
│   ├── pipeline.py       # ETL extraction, embedding & upsert logic
│   └── scrubber.py       # Regex-based PII redaction firewall
├── tests/
│   └── test_scrubber.py  # Pytest unit tests for PII masking
└── README.md
```

---

## Quickstart

### 1. Clone the repo and configure secrets
```bash
git clone [https://github.com/](https://github.com/)<your-username>/support-ticket-etl-rag.git
cd support-ticket-etl-rag
cp .env.example .env
```
Open `.env` and set your `GEMINI_API_KEY`.

### 2. Start PostgreSQL (`pgvector`) and the FastAPI server
```bash
docker compose up --build -d
```

### 3. Run the ETL pipeline to ingest sample tickets
```bash
curl -X POST http://localhost:8000/ingest
```

### 4. Query the bug assistant
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Are customers having payment or checkout issues?", "top_k": 2}'
```
You can also explore and test all endpoints interactively in Swagger UI at `http://localhost:8000/docs`.

### 5. Run unit tests
```bash
docker compose exec api pytest
```

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Returns `{"status": "ok"}` for container health monitoring |
| `POST` | `/ingest` | Triggers `run_pipeline()` to scrub, embed, and upsert tickets |
| `POST` | `/ask` | Runs vector similarity search and returns a cited Gemini summary |

---

## Future Improvements
* Replace mock ticket extraction with a live Support API (e.g., GitHub Issues or Zendesk).
* Upgrade `src/scrubber.py` with **Microsoft Presidio** to detect unstructured PII like person names.
* Automate daily ingestion using a **GitHub Actions** cron workflow or **Prefect**.
