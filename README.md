# AutoFlow — AI lead-automation pipeline

> Inbound lead (webhook / Zapier / CRM / web form) → an OpenAI agent qualifies and structures it → stored → owner notified on Slack + email if it's hot → live React-style dashboard. A reference build of the exact automation stack in the brief.

**Live demo:** _deployed on Vercel (Python runtime)_ · **Stack:** Python · FastAPI · OpenAI · provider-abstracted store + notifications

## Brief → implementation

| Requirement in the brief | Where |
|---|---|
| Automated workflows with APIs & webhooks | `POST /webhook/lead` (accepts any JSON: Zapier, CRM, form) |
| Integrating OpenAI-based AI agents | `autoflow/agent.py` (OpenAI qualifier, deterministic fallback) |
| Internal dashboard | `/` live dashboard (KPIs + lead table, auto-refresh) |
| Connecting PostgreSQL / MySQL | `autoflow/store.py` — `LeadStore` interface, swap in-memory → SQL one line |
| Automating lead processing & notifications | `autoflow/pipeline.py` + `autoflow/notify.py` (Slack + email) |
| Data scraping / structured data processing | raw payload → strict structured lead (`score/category/intent`) |
| Zapier / webhook automation | the webhook accepts arbitrary upstream JSON and 200-acks fast |
| Backend (Python Flask/Django) or Node | Python / FastAPI here; same design ports to Flask/Node |
| API integrations with third-party platforms | OpenAI, Resend (email), Slack — all behind interfaces |
| Docker deployment assistance | stateless ASGI app; Dockerfile/Vercel both trivial |

## How it works

1. A lead hits `/webhook/lead` (or the dashboard form → `/sim`).
2. The AI agent scores it 0–100 and tags `category` (hot/warm/cold/spam/support) + `intent`.
3. It's persisted (in-memory for the demo; Postgres/MySQL in prod via the same interface).
4. Qualified leads (score ≥ 40, not spam) trigger an owner email + Slack post; spam/cold are stored silently to avoid alert fatigue.
5. The dashboard shows it live.

No keys? The deterministic qualifier + in-memory store + dry-run notifications run, so the demo never dead-ends. Set `OPENAI_API_KEY` (+ Slack/email/DB) to go live.

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn autoflow.main:app --reload   # http://localhost:8000
```

## Endpoints

- `GET  /`            — live dashboard
- `POST /webhook/lead`— inbound lead webhook (any JSON)
- `POST /sim`         — same pipeline from the dashboard form
- `GET  /api/leads`   — JSON feed (KPIs + rows)
- `GET  /health`      — status

## Built by

**Waseem Iftikhar** — AI / automation engineer, 7 yrs production Python; webhook-driven LLM pipelines, integrations, dashboards.
