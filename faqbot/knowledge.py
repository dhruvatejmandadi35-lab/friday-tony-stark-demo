"""
FAQ Genie — Knowledge base loading & management
================================================
A "knowledge base" is just a JSON file living in ``faqbot/data/<business>.json``.
Each business (an app, a YouTuber, a SaaS, …) gets its own file so a single
deployment can serve many tenants.

File format::

    {
      "business": "Acme App",
      "greeting": "Hi! I'm the Acme assistant. Ask me anything.",
      "faqs": [
        {"question": "How do I reset my password?",
         "answer": "Open Settings → Account → Reset password.",
         "tags": ["password", "login", "account"]}
      ]
    }
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


@dataclass
class FAQ:
    question: str
    answer: str
    tags: list[str] = field(default_factory=list)


@dataclass
class KnowledgeBase:
    business_id: str
    business: str
    greeting: str
    faqs: list[FAQ]

    @property
    def fallback(self) -> str:
        return (
            f"I'm not totally sure about that one, but you can reach the "
            f"{self.business} team directly and they'll be happy to help."
        )


def _kb_path(business_id: str) -> Path:
    # Guard against path traversal — only allow a simple file stem.
    safe = "".join(c for c in business_id if c.isalnum() or c in ("_", "-"))
    return DATA_DIR / f"{safe}.json"


def load(business_id: str) -> KnowledgeBase:
    """Load a single knowledge base by id. Raises FileNotFoundError if missing."""
    path = _kb_path(business_id)
    if not path.exists():
        raise FileNotFoundError(f"No knowledge base for {business_id!r}")

    raw = json.loads(path.read_text(encoding="utf-8"))
    faqs = [
        FAQ(
            question=item["question"],
            answer=item["answer"],
            tags=[t.lower() for t in item.get("tags", [])],
        )
        for item in raw.get("faqs", [])
    ]
    return KnowledgeBase(
        business_id=business_id,
        business=raw.get("business", business_id),
        greeting=raw.get("greeting", "Hi! Ask me anything."),
        faqs=faqs,
    )


def list_businesses() -> list[dict]:
    """Return a light summary of every knowledge base available."""
    out = []
    for path in sorted(DATA_DIR.glob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        out.append(
            {
                "id": path.stem,
                "business": raw.get("business", path.stem),
                "faq_count": len(raw.get("faqs", [])),
            }
        )
    return out
