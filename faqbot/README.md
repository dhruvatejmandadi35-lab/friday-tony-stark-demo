# 🧞 FAQ Genie

An **embeddable AI FAQ assistant** that businesses — apps, YouTubers, SaaS, any
service — can drop into their website to answer customer questions automatically,
24/7, grounded in their own FAQ.

This is the "AI that automates and answers FAQs" idea, built as a real, runnable
product. It lives alongside the FRIDAY voice demo in this repo but is completely
independent.

---

## Why it's useful

- **For an app / SaaS** → deflect support tickets: password resets, pricing,
  cancellations, platform support — answered instantly.
- **For a YouTuber / creator** → answer the same DMs over and over: upload
  schedule, gear list, sponsorship contact, merch, membership perks.
- **For any service** → a self-serve help bot that never sleeps.

---

## How it works

```
Customer types a question
        │
        ▼
  Retrieve  ──► score every FAQ by relevance (zero deps, always works)
        │
        ▼
  Generate  ──► LLM rephrases the answer naturally, grounded ONLY in your FAQ
        │        (optional — falls back to the best FAQ answer if no API key)
        ▼
  On-brand reply in the chat widget
```

Two modes, automatic:

| Mode | When | Behaviour |
|------|------|-----------|
| **Offline** | No API key set | Returns the best-matching FAQ answer via keyword retrieval. Runs instantly, no cost. |
| **AI** | `OPENAI_API_KEY` or `GROQ_API_KEY` set | An LLM rephrases the matched FAQs into a warm, natural reply — but is told never to invent prices or policies. |

---

## Quick start

```bash
uv sync          # installs fastapi + uvicorn (added to pyproject)
uv run faqbot    # serves on http://127.0.0.1:8080
```

Open <http://127.0.0.1:8080> — a demo page with a live chat widget. Switch
between the **Acme App** (SaaS) and **Nova Creates** (YouTuber) sample
businesses and tap the 💬 bubble.

To enable AI mode, set a key before running:

```bash
export OPENAI_API_KEY=sk-...     # or GROQ_API_KEY=...
uv run faqbot
```

---

## Embedding on a real site

A business adds **one line** to their HTML:

```html
<script src="https://your-host/widget.js"
        data-business="acme_app"
        data-api="https://your-host"></script>
```

A floating help bubble appears, wired to that business's FAQ. `data-accent`
optionally sets the brand colour.

---

## Adding your own business

Drop a JSON file in `faqbot/data/<your_id>.json`:

```json
{
  "business": "Your Brand",
  "greeting": "Hi! Ask me anything.",
  "faqs": [
    {
      "question": "How do I get a refund?",
      "answer": "Email refunds@yourbrand.com within 30 days.",
      "tags": ["refund", "money", "return"]
    }
  ]
}
```

It's picked up automatically — one server can serve **many** businesses
(multi-tenant). The `tags` make keyword matching stronger.

---

## API

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Demo page with the widget |
| `GET` | `/api/businesses` | List all knowledge bases |
| `GET` | `/api/{id}/info` | Greeting + sample questions |
| `POST` | `/api/{id}/ask` | `{"question": "..."}` → `{answer, confident, mode, sources}` |
| `GET` | `/widget.js` | The embeddable widget |

---

## Files

```
faqbot/
├── app.py            # FastAPI app + endpoints
├── engine.py         # retrieval + optional LLM, offline fallback
├── knowledge.py      # load/manage per-business FAQ files
├── data/             # one JSON per business (the knowledge bases)
│   ├── acme_app.json
│   └── creator.json
└── static/
    ├── widget.js     # the embeddable chat widget (zero deps)
    └── demo.html     # live demo page
```
