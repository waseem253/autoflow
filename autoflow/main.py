"""FastAPI app: lead webhook + automation pipeline + live dashboard."""
from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from .pipeline import process_lead
from .store import store

app = FastAPI(title="AutoFlow", version="1.0.0")


@app.get("/health")
def health() -> dict:
    return {"ok": True, "leads": len(store.all())}


@app.post("/webhook/lead")
async def webhook_lead(request: Request) -> JSONResponse:
    """Inbound webhook — accepts any JSON (Zapier, web form, CRM, API).
    200-acks fast so upstream senders don't retry."""
    payload = await request.json()
    if not isinstance(payload, dict):
        return JSONResponse({"error": "expected JSON object"}, status_code=400)
    result = process_lead(payload)
    return JSONResponse({"status": "ok", "lead": result}, status_code=200)


class SimLead(BaseModel):
    name: str = ""
    email: str = ""
    message: str = ""
    source: str = "demo-form"


@app.post("/sim")
def sim(body: SimLead) -> dict:
    return {"status": "ok", "lead": process_lead(body.model_dump())}


@app.get("/api/leads")
def api_leads() -> dict:
    rows = [
        {
            "id": l.id, "name": l.name, "email": l.email, "source": l.source,
            "score": l.score, "category": l.category, "intent": l.intent,
            "status": l.status, "notified": l.notified,
            "message": l.message[:140],
        }
        for l in store.all()
    ]
    agg = {
        "total": len(rows),
        "hot": sum(1 for r in rows if r["category"] == "hot"),
        "notified": sum(1 for r in rows if r["notified"]),
    }
    return {"leads": rows, "agg": agg}


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return _HTML


_HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AutoFlow — Lead Automation</title>
<style>
 :root{--bg:#0b0f17;--card:#131a26;--line:#222c3c;--ink:#e8edf6;--mut:#8a99b3;--g:#2f9e6b;--hot:#e0533d}
 *{box-sizing:border-box;margin:0;padding:0}
 body{font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;background:var(--bg);color:var(--ink);padding:28px}
 .wrap{max-width:1080px;margin:0 auto}
 h1{font-size:20px}.sub{color:var(--mut);font-size:13px;margin:4px 0 20px}
 .row{display:flex;gap:14px;flex-wrap:wrap;margin-bottom:18px}
 .kpi{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 18px;min-width:120px}
 .kpi b{font-size:24px}.kpi span{display:block;color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:.12em;margin-top:4px}
 .grid{display:grid;grid-template-columns:340px 1fr;gap:18px}
 .panel{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px}
 label{display:block;font-size:12px;color:var(--mut);margin:10px 0 4px}
 input,textarea,select{width:100%;background:#0e141f;border:1px solid var(--line);color:var(--ink);border-radius:8px;padding:9px 11px;font-size:13px;outline:none}
 textarea{height:74px;resize:none}
 button{margin-top:14px;width:100%;background:var(--g);border:0;color:#fff;font-weight:600;padding:10px;border-radius:8px;cursor:pointer}
 table{width:100%;border-collapse:collapse;font-size:12.5px}
 th{text-align:left;color:var(--mut);font-weight:600;font-size:11px;text-transform:uppercase;letter-spacing:.08em;padding:8px 6px;border-bottom:1px solid var(--line)}
 td{padding:9px 6px;border-bottom:1px solid #1a2230;vertical-align:top}
 .pill{font-size:10px;font-weight:700;padding:2px 7px;border-radius:999px;text-transform:uppercase}
 .hot{background:#3a1a14;color:#ff8a72}.warm{background:#3a3014;color:#ffd27a}.cold{background:#16263a;color:#7fb5e6}
 .spam{background:#241c2e;color:#c79be0}.support{background:#14302a;color:#7ce0bd}
 .sc{font-family:ui-monospace,Menlo,monospace;font-weight:700}
 .empty{color:var(--mut);text-align:center;padding:30px;font-size:13px}
 .hint{color:var(--mut);font-size:11px;margin-top:10px;line-height:1.5}
 code{background:#0e141f;padding:1px 5px;border-radius:4px}
</style></head><body><div class="wrap">
<h1>AutoFlow &mdash; AI Lead Automation</h1>
<div class="sub">Inbound lead &rarr; OpenAI agent qualifies &amp; structures &rarr; stored &rarr; owner notified if hot. Same pipeline a webhook/Zapier/CRM hits.</div>
<div class="row" id="kpis"></div>
<div class="grid">
 <div class="panel">
  <b style="font-size:13px">Submit a test lead</b>
  <label>Name</label><input id="n" value="Jamie Rivera">
  <label>Email</label><input id="e" value="jamie@acme.io">
  <label>Source</label>
  <select id="s"><option>pricing-page</option><option>demo-request</option><option>contact-form</option><option>referral</option><option>cold-inbound</option></select>
  <label>Message</label><textarea id="m">We're evaluating vendors and have budget approved — can we get pricing and a demo this week?</textarea>
  <button onclick="send()">Run through pipeline</button>
  <div class="hint">Or POST any JSON to <code>/webhook/lead</code> (Zapier/CRM/form). Engine badge shows <code>openai</code> when a key is set, else <code>fallback</code>.</div>
 </div>
 <div class="panel">
  <table><thead><tr><th>Lead</th><th>Source</th><th>Score</th><th>Category</th><th>Status</th></tr></thead>
  <tbody id="rows"><tr><td colspan="5" class="empty">No leads yet — submit one.</td></tr></tbody></table>
 </div>
</div></div>
<script>
async function load(){
 const r=await fetch('/api/leads');const j=await r.json();
 document.getElementById('kpis').innerHTML=
  `<div class="kpi"><b>${j.agg.total}</b><span>Total leads</span></div>
   <div class="kpi"><b style="color:var(--hot)">${j.agg.hot}</b><span>Hot</span></div>
   <div class="kpi"><b style="color:var(--g)">${j.agg.notified}</b><span>Notified</span></div>`;
 const t=document.getElementById('rows');
 if(!j.leads.length){t.innerHTML='<tr><td colspan="5" class="empty">No leads yet — submit one.</td></tr>';return;}
 t.innerHTML=j.leads.map(l=>`<tr>
   <td><b>${esc(l.name)}</b><br><span style="color:var(--mut)">${esc(l.email)}</span><br><span style="color:#5d6f8e">${esc(l.intent)}</span></td>
   <td>${esc(l.source)}</td>
   <td class="sc">${l.score}</td>
   <td><span class="pill ${l.category}">${l.category}</span></td>
   <td>${l.notified?'🔔 notified':l.status}</td></tr>`).join('');
}
function esc(s){return (s||'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
async function send(){
 const b={name:n.value,email:e.value,message:m.value,source:s.value};
 await fetch('/sim',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});
 load();
}
load();
</script></body></html>"""
