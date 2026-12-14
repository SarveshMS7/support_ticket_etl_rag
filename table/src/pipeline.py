import logging
from datetime import datetime, timedelta, timezone
import psycopg2
from psycopg2.extras import execute_values
from sentence_transformers import SentenceTransformer

from src.config import DB_CONFIG, EMBEDDING_MODEL_NAME
from src.scrubber import scrub_pii

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

_embedder = None


def get_embedder() -> SentenceTransformer:
    """Lazy-loads the embedding model once per process."""
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedder


def fetch_daily_tickets() -> list[dict]:
    """Simulates fetching tickets created in the last 24 hours from a support API."""
    since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    logging.info(f"Fetching support tickets created since {since}...")

    return [
        {
            "id": "TCK-1041",
            "created_at": "2026-12-09T08:15:00Z",
            "status": "open",
            "subject": "Checkout crash on Safari 18",
            "body": "Hi, I'm rahul.sharma@example.com. Apple Pay fails with Error 502 from IP 192.168.1.45. Call +91-9876543210.",
        },
        {
            "id": "TCK-1042",
            "created_at": "2026-12-09T09:40:00Z",
            "status": "open",
            "subject": "Export CSV hangs on large date ranges",
            "body": "When exporting >50k rows, the download spinner freezes indefinitely. Contact: ops-team@company.org",
        },
        {
            "id": "TCK-1043",
            "created_at": "2026-12-09T11:05:00Z",
            "status": "investigating",
            "subject": "Webhook retries duplicating invoice emails",
            "body": "Customers received 3 identical receipts after Stripe webhook timeout. Reported by billing@acme.io.",
        },
    ]


def load_tickets_to_db(records: list[tuple]) -> int:
    """Upserts cleaned ticket rows and vector embeddings into PostgreSQL."""
    upsert_query = """
        INSERT INTO support_tickets (ticket_id, created_at, status, clean_subject, clean_body, embedding)
        VALUES %s
        ON CONFLICT (ticket_id) DO UPDATE SET
            status = EXCLUDED.status,
            clean_subject = EXCLUDED.clean_subject,
            clean_body = EXCLUDED.clean_body,
            embedding = EXCLUDED.embedding;
    """
    with psycopg2.connect(**DB_CONFIG) as conn:
        with conn.cursor() as cur:
            execute_values(cur, upsert_query, records)
        conn.commit()

    logging.info(f"Upserted {len(records)} tickets into PostgreSQL.")
    return len(records)


def run_pipeline() -> int:
    """Orchestrates Extract -> Transform (PII + Embed) -> Load."""
    raw_tickets = fetch_daily_tickets()
    if not raw_tickets:
        logging.info("No new tickets found.")
        return 0

    embedder = get_embedder()
    processed_rows = []

    for ticket in raw_tickets:
        clean_subj = scrub_pii(ticket["subject"])
        clean_body = scrub_pii(ticket["body"])
        combined_text = f"Subject: {clean_subj}\nDetails: {clean_body}"
        vector = embedder.encode(combined_text).tolist()

        processed_rows.append((
            ticket["id"],
            ticket["created_at"],
            ticket["status"],
            clean_subj,
            clean_body,
            vector,
        ))

    return load_tickets_to_db(processed_rows)


if __name__ == "__main__":
    run_pipeline()