# Support Ticket ETL & RAG Pipeline

An end-to-end Data & AI Engineering pipeline that ingests daily customer support tickets, scrubs personally identifiable information (PII), stores structured metadata alongside 384-dimensional vector embeddings in PostgreSQL (`pgvector`), and exposes a FastAPI + Gemini RAG endpoint for querying recent bugs.

## Architecture

1. **Extract (`src/pipeline.py`):** Pulls recent support tickets from an external API.
2. **Transform (`src/scrubber.py`):** Strips emails, phone numbers, and IP addresses prior to storage or embedding.
3. **Load (`sql/init.sql`):** Upserts clean records and `all-MiniLM-L6-v2` embeddings into PostgreSQL with an HNSW cosine index.
4. **Serve (`src/api.py`):** Retrieves top-k matching tickets via `pgvector` and generates cited answers using Gemini.

## Quickstart

1. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env and add your GEMINI_API_KEY
   ```

2. **Start PostgreSQL (`pgvector`) and the FastAPI server:**
   ```bash
   docker compose up --build -d
   ```

3. **Run the ETL pipeline to ingest sample tickets:**
   ```bash
   curl -X POST http://localhost:8000/ingest
   ```

4. **Ask the bug assistant:**
   ```bash
   curl -X POST http://localhost:8000/ask \
     -H "Content-Type: application/json" \
     -d '{"question": "Are customers having payment or checkout issues?", "top_k": 2}'
   ```

5. **Run unit tests:**
   ```bash
   docker compose exec api pytest
   ```