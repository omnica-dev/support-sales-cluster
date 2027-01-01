"""Watch-it-work local web UI. Stdlib http.server, localhost only.

WARNING: no authentication. Local-only demo/pilot tool — do not expose to a
network. Nothing is sent anywhere; approvals and simulated sends are local.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Omnica Support &amp; Sales Cluster — watch it work</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#0f172a;color:#e2e8f0}
main{max-width:1000px;margin:auto;padding:16px}
.card{background:#1e293b;border-radius:12px;padding:16px;margin:12px 0}
label{display:block;margin:8px 0 4px}input,textarea{width:100%;padding:10px;border-radius:8px;border:1px solid #475569;background:#0f172a;color:#e2e8f0;box-sizing:border-box}
button{background:#38bdf8;color:#082f49;border:0;border-radius:8px;padding:10px 14px;margin:6px 6px 0 0;cursor:pointer;font-weight:600}
button:focus-visible,input:focus-visible,textarea:focus-visible{outline:3px solid #facc15;outline-offset:2px}
.warn{background:#7f1d1d;padding:10px;border-radius:8px}
pre{white-space:pre-wrap;word-break:break-word;background:#0f172a;padding:10px;border-radius:8px}
.badge{background:#334155;border-radius:999px;padding:2px 10px;font-size:.85em}
@media(max-width:640px){main{padding:8px}button{width:100%}}
</style></head><body><main>
<h1>Omnica Support &amp; Sales Cluster</h1>
<p class="warn"><strong>Local-only, no authentication.</strong> Do not expose this page to a network.
Deterministic offline engine — no live AI model is called. Nothing is sent; outbound drafts need human approval and sends are simulated.</p>

<section class="card" aria-labelledby="chat-h"><h2 id="chat-h">Chat simulator</h2>
<label for="name">Your name (optional)</label><input id="name" autocomplete="name">
<label for="email">Your email (optional, stored locally only)</label><input id="email" type="email" autocomplete="email">
<label for="msg">Message to the cluster</label>
<textarea id="msg" rows="3">How much is a landing page for my cleaning company this month?</textarea>
<button id="send">Ask the cluster</button>
<button id="demo-q">Try a support question</button>
<button id="unknown-q">Try an unknown question</button>
<div aria-live="polite" id="answer"></div>
<h3>Bot-by-bot transcript</h3><pre id="transcript">No run yet.</pre>
<label for="rating">Rate the last answer (1–5)</label>
<input id="rating" type="number" min="1" max="5" value="5">
<button id="rate">Save feedback</button></section>

<section class="card" aria-labelledby="ops-h"><h2 id="ops-h">Operations</h2>
<p id="stats">Loading counters…</p>
<button id="refresh">Refresh all panels</button>
<button id="seed">Seed labeled demo data</button>
<button id="reset">Remove demo data</button>
<h3>Approval queue (human-in-the-loop)</h3><div id="approvals"></div>
<h3>Tickets</h3><pre id="tickets"></pre>
<h3>Leads</h3><pre id="leads"></pre>
<h3>Memory / lessons (inactive until approved)</h3><div id="lessons"></div>
<h3>Feedback</h3><pre id="feedback"></pre>
</section></main>
<script>
let lastRun=null;
const $=id=>document.getElementById(id);
async function api(path,opts){const r=await fetch(path,opts);const d=await r.json();if(!r.ok)throw new Error(d.error||r.status);return d;}
async function ask(){
  const d=await api('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({message:$('msg').value,name:$('name').value,email:$('email').value})});
  lastRun=d.run_id;
  $('answer').innerHTML='<p><span class="badge">route: '+d.route+'</span> <span class="badge">turns: '+d.turns+
    '</span> <span class="badge">token estimate: '+d.token_estimate+'</span></p><pre></pre>';
  $('answer').querySelector('pre').textContent=d.answer+'\\n\\n'+d.note;
  $('transcript').textContent=d.transcript.map(m=>m.sender+' -> '+m.recipient+' ['+m.kind+']\\n'+m.content).join('\\n\\n');
  refresh();
}
async function act(path){try{const d=await api(path,{method:'POST'});alert(d.note||'Done.');}catch(e){alert(e.message);}refresh();}
async function refresh(){
  const s=await api('/api/stats');
  $('stats').textContent='Runs '+s.runs+' · turns '+s.total_turns+' · token estimate '+s.total_token_estimate+
    ' · tickets '+s.tickets+' · leads '+s.leads+' · pending approvals '+s.pending_approvals+
    ' · blocked '+s.blocked_approvals+' · approved lessons '+s.approved_lessons;
  const ap=await api('/api/approvals');
  $('approvals').innerHTML=ap.length?'':'<p>No drafts yet.</p>';
  ap.forEach(a=>{const div=document.createElement('div');
    div.innerHTML='<p><span class="badge">#'+a.id+' '+a.status+'</span></p><pre></pre>';
    div.querySelector('pre').textContent=a.draft+(a.critic_ok?'':'\\nCRITIC: '+a.critic_reasons);
    [['Approve','approve'],['Reject','reject'],['Simulate send (nothing sent)','simulate-send']].forEach(([label,verb])=>{
      const b=document.createElement('button');b.textContent=label+' #'+a.id;
      b.onclick=()=>act('/api/approvals/'+a.id+'/'+verb);div.appendChild(b);});
    $('approvals').appendChild(div);});
  $('tickets').textContent=JSON.stringify(await api('/api/tickets'),null,2);
  $('leads').textContent=JSON.stringify(await api('/api/leads'),null,2);
  $('feedback').textContent=JSON.stringify(await api('/api/feedback'),null,2);
  const ls=await api('/api/lessons');
  $('lessons').innerHTML=ls.length?'':'<p>No lessons yet.</p>';
  ls.forEach(l=>{const div=document.createElement('div');
    div.innerHTML='<p><span class="badge">#'+l.id+' '+l.status+'</span></p><pre></pre>';
    div.querySelector('pre').textContent=l.text+'\\nGuidance: '+l.guidance+'\\nEvidence run: '+l.evidence_run_id;
    const b=document.createElement('button');b.textContent='Approve lesson #'+l.id;
    b.onclick=()=>act('/api/lessons/'+l.id+'/approve');div.appendChild(b);
    $('lessons').appendChild(div);});
}
$('send').onclick=()=>ask().catch(e=>alert(e.message));
$('demo-q').onclick=()=>{$('msg').value='My site is not working and shows an error, please help with support.';ask().catch(e=>alert(e.message));};
$('unknown-q').onclick=()=>{$('msg').value='What is the weather on Mars tomorrow?';ask().catch(e=>alert(e.message));};
$('refresh').onclick=refresh;
$('seed').onclick=()=>act('/api/seed-demo');
$('reset').onclick=()=>act('/api/reset-demo');
$('rate').onclick=async()=>{if(!lastRun){alert('Ask something first.');return;}
  await api('/api/feedback',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({run_id:lastRun,rating:Number($('rating').value)})});refresh();};
refresh();
</script></body></html>"""


def make_handler(cluster):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            routes = {
                "/api/stats": lambda: cluster.store.stats(),
                "/api/tickets": lambda: cluster.store.tickets(),
                "/api/leads": lambda: cluster.store.leads(),
                "/api/approvals": lambda: cluster.store.approvals(),
                "/api/lessons": lambda: cluster.store.lessons(),
                "/api/feedback": lambda: cluster.store.feedback(),
                "/api/runs": lambda: cluster.store.recent_runs(),
            }
            if self.path == "/":
                body = HTML.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path in routes:
                self._json(routes[self.path]())
            else:
                self._json({"error": "not found"}, 404)

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                data = json.loads(raw or b"{}")
            except json.JSONDecodeError:
                data = {}
            try:
                if self.path == "/api/chat":
                    if not str(data.get("message", "")).strip():
                        return self._json({"error": "message required"}, 400)
                    return self._json(cluster.run(data["message"],
                                                  data.get("name", ""),
                                                  data.get("email", "")))
                if self.path == "/api/feedback":
                    fid = cluster.record_feedback(int(data["run_id"]),
                                                  int(data["rating"]),
                                                  data.get("note", ""))
                    return self._json({"feedback_id": fid})
                if self.path == "/api/seed-demo":
                    return self._json({"seeded_run": cluster.store.seed_demo(),
                                       "note": "Labeled demo data seeded; removable via reset."})
                if self.path == "/api/reset-demo":
                    return self._json({"removed": cluster.store.reset_demo(),
                                       "note": "Demo data removed."})
                parts = self.path.strip("/").split("/")
                if len(parts) == 4 and parts[0] == "api" and parts[1] == "approvals":
                    aid, verb = int(parts[2]), parts[3]
                    if verb == "approve":
                        cluster.approve_draft(aid)
                        return self._json({"note": "Approved. Still not sent — simulate-send only exports text."})
                    if verb == "reject":
                        cluster.reject_draft(aid)
                        return self._json({"note": "Rejected."})
                    if verb == "edit":
                        return self._json(cluster.edit_draft(aid, data.get("draft", "")))
                    if verb == "simulate-send":
                        return self._json(cluster.simulate_send(aid))
                if len(parts) == 4 and parts[0] == "api" and parts[1] == "lessons":
                    if parts[3] == "approve":
                        cluster.approve_lesson(int(parts[2]))
                        return self._json({"note": "Lesson approved and now active in retrieval."})
                    if parts[3] == "reject":
                        cluster.reject_lesson(int(parts[2]))
                        return self._json({"note": "Lesson rejected."})
                return self._json({"error": "not found"}, 404)
            except (ValueError, KeyError) as exc:
                return self._json({"error": str(exc)}, 400)

    return Handler


def serve(cluster, host="127.0.0.1", port=8765):
    server = ThreadingHTTPServer((host, port), make_handler(cluster))
    print(f"Watch-it-work UI: http://{host}:{port}  (local-only, no auth — do not expose)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
