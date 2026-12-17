from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import psycopg2
from google import genai

from src.config import DB_CONFIG, GEMINI_API_KEY
from src.pipeline import get_embedder, run_pipeline

app = FastAPI(
    title="Support Ticket RAG API",
    description="Internal engineering assistant for querying recent scrubbed customer bug reports.",
    version="1.0.0",
)


class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=3, examples=["Are users reporting Safari checkout errors?"])
    top_k: int = Field(default=3, ge=1, le=10)


class TicketSource(BaseModel):
    ticket_id: str
    status: str
    subject: str
    similarity: float


class AnswerResponse(BaseModel):
    answer: str
    sources: list[TicketSource]


def retrieve_similar_tickets(question: str, top_k: int) -> list[dict]:
    """Finds top-k nearest tickets using pgvector cosine distance."""
    embedder = get_embedder()
    query_vector = embedder.encode(question).tolist()

    sql = """
        SELECT ticket_id, status, clean_subject, clean_body,
               1 - (embedding <=> %s::vector) AS similarity
        FROM support_tickets
        ORDER BY embedding <=> %s::vector
        LIMIT %s;
    """
    with psycopg2.connect(**DB_CONFIG) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (query_vector, query_vector, top_k))
            rows = cur.fetchall()

    return [
        {
            "ticket_id": row[0],
            "status": row[1],
            "subject": row[2],
            "body": row[3],
            "similarity": round(float(row[4]), 4),
        }
        for row in rows
    ]


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/ingest")
def trigger_ingestion():
    """Manually triggers the daily ETL + embedding pipeline."""
    count = run_pipeline()
    return {"status": "completed", "tickets_processed": count}


@app.post("/ask", response_model=AnswerResponse)
def ask_bug_assistant(payload: QuestionRequest):
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY is not configured.")

    matches = retrieve_similar_tickets(payload.question, payload.top_k)
    if not matches:
        return AnswerResponse(
            answer="No support tickets found in the database. Run POST /ingest first.",
            sources=[],
        )

    context_blocks = "\n\n".join(
        f"[{m['ticket_id']} | status: {m['status']}] {m['subject']}: {m['body']}"
        for m in matches
    )

    prompt = (
        "You are an internal engineering support assistant. Answer the engineer's question "
        "using ONLY the scrubbed support tickets below. Cite ticket IDs (e.g., TCK-1041) "
        "when referencing specific bugs. If the tickets do not contain the answer, say so.\n\n"
        f"Support Tickets:\n{context_blocks}\n\n"
        f"Engineer Question: {payload.question}"
    )

    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )

    sources = [
        TicketSource(
            ticket_id=m["ticket_id"],
            status=m["status"],
            subject=m["subject"],
            similarity=m["similarity"],
        )
        for m in matches
    ]

    return AnswerResponse(answer=response.text, sources=sources)