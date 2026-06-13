"""
FAQ Genie — Web API
===================
A drop-in FAQ assistant any business can deploy. Point an embeddable widget at
``/ask`` and customers get instant, AI-grounded answers from your own FAQ.

Run:
  uv run faqbot           # serves on http://127.0.0.1:8080
  uv run faqbot --reload  # dev auto-reload

Endpoints:
  GET  /                       → live demo page with the chat widget
  GET  /health                 → health check
  GET  /api/businesses         → list available knowledge bases
  GET  /api/{business_id}/info → greeting + sample questions for one business
  POST /api/{business_id}/ask  → {"question": "..."} → {"answer": "...", ...}
  GET  /widget.js              → the embeddable chat widget
"""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import engine, knowledge

STATIC = Path(__file__).parent / "static"

app = FastAPI(
    title="FAQ Genie",
    description="An embeddable AI FAQ assistant for apps, creators, and services.",
    version="1.0.0",
)

# Allow the widget to be embedded on any business's own website.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)


class AskResponse(BaseModel):
    answer: str
    confident: bool
    mode: str
    sources: list[str]


def _load_kb(business_id: str) -> knowledge.KnowledgeBase:
    try:
        return knowledge.load(business_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Unknown business {business_id!r}")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/businesses")
def businesses() -> dict:
    return {"businesses": knowledge.list_businesses()}


@app.get("/api/{business_id}/info")
def info(business_id: str) -> dict:
    kb = _load_kb(business_id)
    return {
        "business": kb.business,
        "greeting": kb.greeting,
        "sample_questions": [f.question for f in kb.faqs[:4]],
    }


@app.post("/api/{business_id}/ask", response_model=AskResponse)
def ask(business_id: str, req: AskRequest) -> AskResponse:
    kb = _load_kb(business_id)
    result = engine.answer(kb, req.question)
    return AskResponse(
        answer=result.text,
        confident=result.confident,
        mode=result.mode,
        sources=result.sources,
    )


@app.get("/widget.js")
def widget() -> FileResponse:
    return FileResponse(STATIC / "widget.js", media_type="application/javascript")


@app.get("/")
def demo() -> FileResponse:
    return FileResponse(STATIC / "demo.html", media_type="text/html")


def main() -> None:
    """Console entry point: ``uv run faqbot``."""
    import uvicorn

    reload = "--reload" in sys.argv
    uvicorn.run("faqbot.app:app", host="127.0.0.1", port=8080, reload=reload)


if __name__ == "__main__":
    main()
