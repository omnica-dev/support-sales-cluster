"""Orchestrator + bot roster for the Support & Sales cluster.

Bots: Intake/Router, Support, Sales Qualifier, Claims Critic,
Memory-Keeper, Follow-up Drafter. They pass structured messages through
this orchestrator; every message lands in the audit transcript (SQLite).

Reasoning is a deterministic local engine over config/knowledge_base.json.
No live LLM is called (see llm_adapter.py — roadmap, not live).
Unknown questions escalate honestly; the cluster never invents facts.
Nothing is ever sent: outbound drafts wait in a human approval queue and
"send" is simulated and labeled.
"""
import json
import os
import re

from .critic import check_draft
from .llm_adapter import OfflineAdapter
from .store import Store

DEFAULT_KB = os.path.join(os.path.dirname(__file__), "..", "..", "config", "knowledge_base.json")

SUPPORT_WORDS = ["broken", "not working", "error", "bug", "issue", "down",
                  "can't log", "cannot log", "help with", "support", "fix",
                  "crash", "stuck", "problem"]
SALES_WORDS = ["price", "pricing", "cost", "how much", "quote", "buy",
               "website", "landing", "care plan", "pilot", "interested",
               "sign up", "hire", "build me", "need a site", "need an app"]
BUSINESS_TYPES = ["home care", "clinic", "cleaning", "trades", "plumbing",
                  "hvac", "restaurant", "retail", "salon", "grooming",
                  "agency", "contractor", "law firm", "dental"]
SENSITIVE_PATTERNS = [
    (re.compile(r"(?i)(password|passwd|pwd)\s*[:=]\s*\S+"), r"\1=[REDACTED]"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED-ID]"),
    (re.compile(r"\b(?:\d[ -]?){13,16}\b"), "[REDACTED-NUMBER]"),
]


def redact(text):
    found = False
    for pat, repl in SENSITIVE_PATTERNS:
        text, n = pat.subn(repl, text)
        found = found or n > 0
    return text, found


def estimate_tokens(text):
    return max(1, int(len(text.split()) * 1.3))


class Cluster:
    def __init__(self, kb_path=None, db_path=":memory:", max_turns=None,
                 max_token_estimate=None):
        with open(kb_path or DEFAULT_KB, encoding="utf-8") as fh:
            self.kb = json.load(fh)
        self.store = Store(db_path)
        limits = self.kb.get("limits", {})
        self.max_turns = max_turns or limits.get("max_turns", 12)
        self.max_token_estimate = max_token_estimate or limits.get("max_token_estimate", 4000)
        self.llm = OfflineAdapter()  # roadmap only; never called for answers
        self.allowed_prices = [p["amount"] for p in self.kb["pricing"].values() if p["amount"]]

    # -- knowledge base -------------------------------------------------
    def kb_search(self, text):
        low = text.lower()
        best, best_score = None, 0
        for entry in self.kb["entries"]:
            score = sum(1 for kw in entry["keywords"] if kw in low)
            if score > best_score:
                best, best_score = entry, score
        return best if best_score else None

    def price(self, key):
        p = self.kb["pricing"][key]
        plus = "+" if p.get("plus") else ""
        return f"${p['amount']}{plus}"

    # -- learning: retrieval of APPROVED lessons only --------------------
    def retrieve_lessons(self, text):
        low = text.lower()
        hits = []
        for lesson in self.store.lessons(status="approved"):
            triggers = json.loads(lesson["trigger_keywords"])
            if any(t.lower() in low for t in triggers):
                hits.append(lesson)
        return hits

    def propose_lesson(self, text, trigger_keywords, guidance, route_hint,
                       evidence_run_id):
        """Memory-Keeper proposal. Inactive until a human approves it."""
        return self.store.add_lesson(text, trigger_keywords, guidance,
                                     route_hint, evidence_run_id)

    def approve_lesson(self, lesson_id):
        self.store.set_lesson_status(lesson_id, "approved")

    def reject_lesson(self, lesson_id):
        self.store.set_lesson_status(lesson_id, "rejected")

    # -- approvals: human-in-the-loop ------------------------------------
    def queue_draft(self, run_id, kind, draft):
        verdict = check_draft(draft, self.allowed_prices)
        approval_id = self.store.add_approval(
            run_id, kind, draft, verdict["ok"], verdict["reasons"])
        return approval_id, verdict

    def approve_draft(self, approval_id):
        row = self.store.get_approval(approval_id)
        if not row:
            raise KeyError("no such approval")
        if not row["critic_ok"] or row["status"] == "blocked":
            raise ValueError("Blocked draft cannot be approved; edit it first so the Critic re-checks it.")
        if row["status"] not in ("pending",):
            raise ValueError(f"Draft is {row['status']}, not pending.")
        self.store.set_approval_status(approval_id, "approved")

    def edit_draft(self, approval_id, new_text):
        row = self.store.get_approval(approval_id)
        if not row:
            raise KeyError("no such approval")
        verdict = check_draft(new_text, self.allowed_prices)
        status = "pending" if verdict["ok"] else "blocked"
        self.store.update_approval(approval_id, new_text, verdict["ok"],
                                   verdict["reasons"], status)
        return verdict

    def reject_draft(self, approval_id):
        self.store.set_approval_status(approval_id, "rejected")

    def simulate_send(self, approval_id):
        """Simulated send. Exports draft text only; nothing leaves the machine."""
        row = self.store.get_approval(approval_id)
        if not row:
            raise KeyError("no such approval")
        if row["status"] != "approved":
            raise ValueError("Cannot send an unapproved draft. Human approval is required first.")
        self.store.set_approval_status(approval_id, "simulated_sent")
        return {"simulated": True, "sent": False,
                "note": "SIMULATED send — nothing was actually sent. Draft text exported only.",
                "draft": row["draft"]}

    def record_feedback(self, run_id, rating, note=""):
        fid = self.store.add_feedback(run_id, rating, note)
        if int(rating) <= 2:
            self.store.add_strategy_suggestion(
                f"Low rating ({rating}/5) on run {run_id}: review routing/answer "
                f"strategy. Suggestion only — never auto-applied.", run_id)
        return fid

    # -- main run ----------------------------------------------------------
    def run(self, user_message, name="", email=""):
        clean, sensitive = redact(user_message.strip())
        transcript = []

        def say(sender, recipient, kind, content, meta=None):
            transcript.append({"sender": sender, "recipient": recipient,
                               "kind": kind, "content": content, "meta": meta or {}})

        low = clean.lower()
        lessons = self.retrieve_lessons(clean)
        route = None
        for lesson in lessons:
            if lesson["route_hint"] in ("support", "sales"):
                route = lesson["route_hint"]
        if route is None:
            if any(w in low for w in SUPPORT_WORDS):
                route = "support"
            elif any(w in low for w in SALES_WORDS) or self.kb_search(clean):
                route = "sales" if any(w in low for w in SALES_WORDS) else "support"
            else:
                route = "unknown"

        say("Visitor", "Intake/Router", "message", clean)
        say("Intake/Router", "Orchestrator", "route",
            f"Classified as '{route}'.",
            {"route": route, "sensitive_redacted": sensitive})
        if sensitive:
            say("Intake/Router", "Visitor", "warning",
                "Please do not paste passwords, medical details, or financial "
                "details here. Sensitive-looking text was redacted before storage.")
        for lesson in lessons:
            say("Memory-Keeper", "Orchestrator", "lesson-retrieved",
                f"Approved lesson #{lesson['id']} applies: {lesson['guidance']} "
                f"(evidence: run {lesson['evidence_run_id']})")

        ticket_id = lead_id = None
        quote = []
        if route == "support":
            answer, ticket_id = self._support(clean, say)
        elif route == "sales":
            answer, lead_id, quote = self._sales(clean, name, email, say)
        else:
            answer, ticket_id = self._unknown(clean, say)

        if lessons:
            guidance = " ".join(l["guidance"] for l in lessons)
            answer = answer + f"\n\n(Learned guidance applied: {guidance})"

        # Follow-up Drafter -> Claims Critic -> approval queue
        draft = self._followup_draft(route, answer, name)
        say("Follow-up Drafter", "Claims Critic", "draft", draft)
        verdict = check_draft(draft, self.allowed_prices)
        say("Claims Critic", "Orchestrator", "verdict",
            "Draft passes claims check; queued for human approval. Nothing sent."
            if verdict["ok"] else
            "Draft BLOCKED: " + "; ".join(verdict["reasons"]))
        say("Memory-Keeper", "Orchestrator", "note",
            "Run recorded. Any new lesson from this run stays pending until a human approves it.")

        turns = len(transcript)
        tokens = sum(estimate_tokens(m["content"]) for m in transcript)
        stopped = "completed"
        if turns > self.max_turns:
            stopped = "turn-limit"
            transcript = transcript[:self.max_turns]
            turns = len(transcript)
        if tokens > self.max_token_estimate:
            stopped = "cost-limit"

        run_id = self.store.add_run(route, clean, answer, turns, tokens, stopped)
        for i, m in enumerate(transcript):
            self.store.add_message(run_id, i, m["sender"], m["recipient"],
                                   m["kind"], m["content"], m["meta"])
        # backfill run_id on ticket/lead created pre-run (stored with 0)
        for table, rid in (("tickets", ticket_id), ("leads", lead_id)):
            if rid:
                self.store.conn.execute(
                    f"UPDATE {table} SET run_id=? WHERE id=?", (run_id, rid))
        self.store.conn.commit()
        approval_id, _ = self.queue_draft(run_id, "follow-up", draft)

        if route == "unknown":
            self.propose_lesson(
                f"Unanswered question needs a KB entry or guidance: {clean[:120]}",
                [w for w in re.findall(r"[a-z]{4,}", low)][:3],
                "Escalate to Alonza; do not guess. (Edit this guidance before approving.)",
                None, run_id)
            self.store.add_strategy_suggestion(
                "Unknown question escalated; consider adding a knowledge-base entry. "
                "Suggestion only — never auto-applied.", run_id)

        return {"run_id": run_id, "route": route, "answer": answer,
                "transcript": transcript, "turns": turns,
                "token_estimate": tokens, "stopped_reason": stopped,
                "ticket_id": ticket_id, "lead_id": lead_id,
                "approval_id": approval_id, "quote": quote,
                "lessons_applied": [l["id"] for l in lessons],
                "sensitive_redacted": sensitive,
                "sent": False,
                "note": "Nothing was sent. Follow-up draft waits in the approval queue."}

    # -- bot behaviours ----------------------------------------------------
    def _support(self, clean, say):
        low = clean.lower()
        severity = ("high" if any(w in low for w in ("urgent", "down", "can't log", "cannot log"))
                    else "medium" if any(w in low for w in ("error", "broken", "crash", "not working"))
                    else "low")
        entry = self.kb_search(clean)
        ticket_id = self.store.add_ticket(0, severity, clean[:200])
        say("Support", "Orchestrator", "ticket",
            f"Created local ticket #{ticket_id} (severity: {severity}). "
            "Escalation path: Alonza reviews open tickets; contact "
            f"{self.kb['contact_email']}.")
        if entry:
            answer = f"{entry['answer']}\n\n[Source: kb:{entry['id']}]"
            say("Support", "Visitor", "answer", answer)
        else:
            answer = ("I don't know that from my knowledge base, so I won't guess. "
                      f"I've created ticket #{ticket_id} and escalated it to Alonza "
                      f"({self.kb['contact_email']}). Please don't paste passwords, "
                      "medical, or financial details.")
            say("Support", "Visitor", "escalation", answer)
        return answer, ticket_id

    def _unknown(self, clean, say):
        ticket_id = self.store.add_ticket(0, "low", "Unknown question: " + clean[:180])
        answer = ("I don't know — that's outside my knowledge base, and I won't invent an answer. "
                  f"I've logged ticket #{ticket_id} and escalated it to Alonza "
                  f"({self.kb['contact_email']}).")
        say("Intake/Router", "Visitor", "escalation", answer)
        return answer, ticket_id

    def _sales(self, clean, name, email, say):
        low = clean.lower()
        business = next((b for b in BUSINESS_TYPES if b in low), "not stated")
        timeline = ("as soon as possible" if "asap" in low or "urgent" in low
                    else "this month" if "this month" in low
                    else "next month" if "next month" in low else "not stated")
        budget_match = re.search(r"(under|below|max|budget of|around)\s*\$?\s*(\d[\d,]*)", low)
        budget = f"{budget_match.group(1)} ${budget_match.group(2)}" if budget_match else "not stated (optional)"
        email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", clean)
        email = email or (email_match.group(0) if email_match else "")

        quote = []
        if "landing" in low or "campaign" in low:
            bundled = "website" in low or "site" in low or "bundle" in low
            key = "campaign_landing_page_bundled" if bundled else "campaign_landing_page"
            need = "Campaign Landing Page"
            quote.append((self.kb["pricing"][key]["label"], self.kb["pricing"][key]["amount"]))
            if bundled:
                quote.append((self.kb["pricing"]["starter_site"]["label"],
                              self.kb["pricing"]["starter_site"]["amount"]))
        elif any(w in low for w in ("app", "tool", "software", "dashboard", "portal")):
            need = "Tool/App"
            quote.append((self.kb["pricing"]["tool_app"]["label"] + " (scoped in writing)",
                          self.kb["pricing"]["tool_app"]["amount"]))
            quote.append(("Then: 14-day pilot, then Tool subscription $49/mo/location", 0))
        elif "care" in low:
            need = "Care Plan"
            quote.append((self.kb["pricing"]["care_basic"]["label"] + " (tiers $49/$79/$99 per month)",
                          self.kb["pricing"]["care_basic"]["amount"]))
        else:
            need = "Website"
            key = ("business_site" if any(w in low for w in ("booking", "ecommerce", "store", "many pages"))
                   else "starter_site")
            quote.append((self.kb["pricing"][key]["label"], self.kb["pricing"][key]["amount"]))

        total = sum(amount for _, amount in quote)
        lines = "\n".join(f"- {label}: ${amount}" for label, amount in quote)
        entry = self.kb_search(clean)
        # Visitor-stated budget is shown without a $ amount so the Claims
        # Critic never mistakes it for a quoted price.
        budget_display = budget.replace("$", "") + " (your stated band)" if "$" in budget else budget
        answer = (f"Happy to help. Based on what you said (business: {business}; "
                  f"need: {need}; timeline: {timeline}; budget: {budget_display}), "
                  f"the published, no-surprises pricing is:\n{lines}\n"
                  f"Quoted total from published pricing: ${total} "
                  "(plus any monthly items noted above). "
                  "Alonza confirms scope in writing before anything is agreed. "
                  f"Contact: {self.kb['contact_email']}.")
        if entry:
            answer += f"\n\n[Source: kb:{entry['id']}]"
        say("Sales Qualifier", "Orchestrator", "qualification",
            f"business={business}; need={need}; timeline={timeline}; budget={budget}")
        say("Sales Qualifier", "Visitor", "quote", answer)
        lead_id = self.store.add_lead(
            0, name or "not stated", email or "not stated", business, need,
            timeline, budget, "; ".join(f"{l} ${a}" for l, a in quote), total)
        say("Sales Qualifier", "Orchestrator", "lead",
            f"Captured lead #{lead_id} locally. No message sent; follow-up draft "
            "goes to the human approval queue.")
        return answer, lead_id, quote

    def _followup_draft(self, route, answer, name):
        greeting = f"Hi {name}," if name else "Hi there,"
        if route == "sales":
            body = ("Thanks for your interest in Omnica. " + answer.split("\n\n[Source")[0] +
                    f"\n\nReply here or email {self.kb['contact_email']} and Alonza will confirm next steps.")
        elif route == "support":
            body = ("Thanks for reaching out. " + answer.split("\n\n[Source")[0] +
                    "\n\nAlonza reviews every ticket personally.")
        else:
            body = ("Thanks for your question. I don't have that in my knowledge base yet, "
                    f"so Alonza will follow up directly ({self.kb['contact_email']}).")
        return greeting + "\n\n" + body + "\n\n— Omnica (draft, pending human approval; not sent)"
