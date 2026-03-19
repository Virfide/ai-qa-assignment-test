import json
import time
import random
from fastapi import FastAPI
from pydantic import BaseModel, field_validator

app = FastAPI(title="RAG Mock API")

with open("scenarios.json", encoding="utf-8") as f:
    SCENARIOS = json.load(f)

# Build lookup dict from known questions
KNOWN_QA = {}
for item in SCENARIOS["known_questions"]:
    key = item["question"].strip().lower().rstrip("?")
    KNOWN_QA[key] = item


class QueryRequest(BaseModel):
    question: str

    @field_validator("question")
    @classmethod
    def question_not_empty(cls, v):
        if not v.strip():
            raise ValueError("question must not be empty")
        return v


class QueryResponse(BaseModel):
    answer: str
    confidence: float
    sources: list[str]
    latency_ms: int


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest):
    start = time.time()

    normalized = req.question.strip().lower().rstrip("?")
    match = KNOWN_QA.get(normalized)

    if match:
        answer = match["answer"]
        confidence = match["confidence"] + random.uniform(-0.03, 0.03)
        sources = match["sources"]
    else:
        answer = "I don't have enough information to answer that."
        confidence = random.uniform(0.1, 0.4)
        sources = []

    latency = int((time.time() - start) * 1000) + random.randint(50, 300)

    return QueryResponse(
        answer=answer,
        confidence=round(min(max(confidence, 0.0), 1.0), 4),
        sources=sources,
        latency_ms=latency,
    )


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5055)