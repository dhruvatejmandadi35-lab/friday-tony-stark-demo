"""
FAQ Genie — Answer engine
==========================
Two-stage pipeline:

1. **Retrieve** — score every FAQ in the knowledge base against the user's
   question using lightweight token overlap (works with zero dependencies and
   zero API keys, so the bot always runs).

2. **Generate** — if an LLM key is configured, rephrase the retrieved answer(s)
   into a single natural reply grounded *only* in the knowledge base. If no key
   is present, we return the best-matching answer verbatim (offline mode).

This graceful degradation means a business can try it instantly, then flip on
"AI mode" by adding one API key.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

import httpx

from .knowledge import FAQ, KnowledgeBase

# Words that carry no signal when matching questions.
_STOPWORDS = {
    "a", "an", "the", "is", "are", "do", "does", "i", "you", "my", "me", "to",
    "how", "what", "where", "when", "can", "for", "of", "on", "in", "and", "or",
    "your", "with", "it", "this", "that", "be", "get", "have", "if", "any",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> set[str]:
    return {t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOPWORDS}


@dataclass
class Match:
    faq: FAQ
    score: float


def retrieve(kb: KnowledgeBase, query: str, top_k: int = 3) -> list[Match]:
    """Return the top_k FAQs ranked by relevance to the query."""
    q = _tokens(query)
    if not q:
        return []

    scored: list[Match] = []
    for faq in kb.faqs:
        # Question tokens count full, tag tokens count as a strong boost.
        haystack = _tokens(faq.question) | set(faq.tags)
        overlap = q & haystack
        if not overlap:
            continue
        # Normalise by query size so short and long questions compare fairly,
        # and give tag hits a little extra weight.
        tag_hits = len(q & set(faq.tags))
        score = (len(overlap) + 0.5 * tag_hits) / len(q)
        scored.append(Match(faq=faq, score=score))

    scored.sort(key=lambda m: m.score, reverse=True)
    return scored[:top_k]


# --------------------------------------------------------------------------- #
# LLM layer (optional)
# --------------------------------------------------------------------------- #

def _llm_config() -> dict | None:
    """Resolve an OpenAI-compatible endpoint from env, or None for offline mode."""
    if key := os.getenv("OPENAI_API_KEY"):
        return {
            "url": "https://api.openai.com/v1/chat/completions",
            "key": key,
            "model": os.getenv("FAQBOT_MODEL", "gpt-4o-mini"),
        }
    if key := os.getenv("GROQ_API_KEY"):
        return {
            "url": "https://api.groq.com/openai/v1/chat/completions",
            "key": key,
            "model": os.getenv("FAQBOT_MODEL", "llama-3.3-70b-versatile"),
        }
    return None


def _build_prompt(kb: KnowledgeBase, query: str, matches: list[Match]) -> list[dict]:
    context = "\n\n".join(
        f"Q: {m.faq.question}\nA: {m.faq.answer}" for m in matches
    ) or "(no relevant entries found)"

    system = (
        f"You are the friendly support assistant for {kb.business}. "
        "Answer the customer using ONLY the FAQ entries provided. "
        "Be warm, concise (1-3 sentences), and conversational. "
        "If the FAQ entries don't cover the question, say so briefly and suggest "
        "they contact the team — never invent details, prices, or policies."
    )
    user = f"FAQ knowledge base:\n{context}\n\nCustomer question: {query}"
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def _generate(kb: KnowledgeBase, query: str, matches: list[Match], cfg: dict) -> str:
    resp = httpx.post(
        cfg["url"],
        headers={"Authorization": f"Bearer {cfg['key']}"},
        json={
            "model": cfg["model"],
            "messages": _build_prompt(kb, query, matches),
            "temperature": 0.3,
            "max_tokens": 250,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


# --------------------------------------------------------------------------- #
# Public API
# --------------------------------------------------------------------------- #

@dataclass
class Answer:
    text: str
    confident: bool
    mode: str  # "ai" | "offline"
    sources: list[str]  # the FAQ questions used to answer


# Below this retrieval score we treat the match as "not confident".
_CONFIDENCE_THRESHOLD = 0.34


def answer(kb: KnowledgeBase, query: str) -> Answer:
    """Answer a question against a knowledge base."""
    matches = retrieve(kb, query)
    confident = bool(matches) and matches[0].score >= _CONFIDENCE_THRESHOLD
    sources = [m.faq.question for m in matches]
    cfg = _llm_config()

    if cfg:
        try:
            text = _generate(kb, query, matches, cfg)
            return Answer(text=text, confident=confident, mode="ai", sources=sources)
        except (httpx.HTTPError, KeyError, IndexError):
            # Fall through to offline mode if the LLM call fails for any reason.
            pass

    # Offline mode: return the best matching answer, or a graceful fallback.
    if confident:
        text = matches[0].faq.answer
    elif matches:
        text = f"{matches[0].faq.answer}\n\n(Was that what you meant? If not, " \
               f"try rephrasing.)"
    else:
        text = kb.fallback
    return Answer(text=text, confident=confident, mode="offline", sources=sources)
