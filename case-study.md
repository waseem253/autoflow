# AutoFlow — AI Lead-Automation Pipeline

**Live demo:** https://autoflow-xi-ashy.vercel.app

## The problem

A digital-operations agency automates daily processes for e-commerce and local-service businesses. A recurring need across clients: inbound leads (web forms, Zapier, CRMs) that must be qualified, structured, stored, and routed to the right people — fast, reliably, and without alert fatigue.

## The build

A FastAPI service: a webhook accepts any upstream JSON and 200-acks fast so senders never retry-storm; an OpenAI agent scores the lead 0–100 and tags category (hot/warm/cold/spam/support) and intent, with a deterministic rule-based fallback so it never blocks; the structured lead is persisted behind a Postgres/MySQL interface; qualified leads (score ≥ 40, not spam) auto-notify the owner via email + Slack while spam/cold are stored silently; and a live dashboard shows KPIs and the lead table.

## Architecture

```
Web form / Zapier / CRM / API
   → POST /webhook/lead → validate + normalize
   → AI qualify (OpenAI · deterministic fallback)
   → persist (LeadStore: Postgres / MySQL)
   → if qualified: owner email + Slack ; else: stored silently
   → live dashboard
```

OpenAI, the datastore, email and Slack each sit behind an interface — wiring real credentials and a database is configuration, not a rewrite. With no keys the deterministic qualifier + in-memory store + dry-run notifications run, so the demo is always live and testable offline.

## Why it matters

- **Webhook-safe** — arbitrary upstream JSON, fast ack, no retry storms.
- **No alert fatigue** — qualification decides notify vs. silent, the core of "automating lead processing".
- **Degrades gracefully** — no model key still yields structured, stored, demoable leads — how automations stay alive in production.

## Stack

Python · FastAPI · OpenAI · Postgres / MySQL · Slack + email · Vercel (Python runtime)

---

**Waseem Iftikhar** — AI / Backend Engineer
