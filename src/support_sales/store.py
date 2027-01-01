"""SQLite persistence: runs, messages, tickets, leads, approvals,
feedback, lessons, strategy suggestions. Stdlib sqlite3 only."""
import json
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, created REAL, route TEXT,
  user_message TEXT, answer TEXT, turns INTEGER, token_estimate INTEGER,
  stopped_reason TEXT, is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, run_id INTEGER,
  seq INTEGER, sender TEXT, recipient TEXT, kind TEXT, content TEXT, meta TEXT);
CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, created REAL, run_id INTEGER,
  severity TEXT, summary TEXT, status TEXT DEFAULT 'open', is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY, created REAL, run_id INTEGER,
  name TEXT, email TEXT, business_type TEXT, need TEXT, timeline TEXT,
  budget_band TEXT, recommendation TEXT, quote_total INTEGER, is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY, created REAL, run_id INTEGER,
  kind TEXT, draft TEXT, critic_ok INTEGER, critic_reasons TEXT,
  status TEXT DEFAULT 'pending', is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY, created REAL, run_id INTEGER,
  rating INTEGER, note TEXT);
CREATE TABLE IF NOT EXISTS lessons(id INTEGER PRIMARY KEY, created REAL, text TEXT,
  trigger_keywords TEXT, guidance TEXT, route_hint TEXT, evidence_run_id INTEGER,
  status TEXT DEFAULT 'pending', is_demo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS strategy_suggestions(id INTEGER PRIMARY KEY, created REAL,
  text TEXT, evidence_run_id INTEGER, status TEXT DEFAULT 'pending');
"""


class Store:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def _insert(self, sql, params):
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur.lastrowid

    def _rows(self, sql, params=()):
        return [dict(r) for r in self.conn.execute(sql, params).fetchall()]

    # runs / messages
    def add_run(self, route, user_message, answer, turns, tokens, stopped, is_demo=0):
        return self._insert(
            "INSERT INTO runs(created,route,user_message,answer,turns,token_estimate,stopped_reason,is_demo)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (time.time(), route, user_message, answer, turns, tokens, stopped, is_demo))

    def add_message(self, run_id, seq, sender, recipient, kind, content, meta=None):
        return self._insert(
            "INSERT INTO messages(run_id,seq,sender,recipient,kind,content,meta) VALUES(?,?,?,?,?,?,?)",
            (run_id, seq, sender, recipient, kind, content, json.dumps(meta or {})))

    def messages_for_run(self, run_id):
        return self._rows("SELECT * FROM messages WHERE run_id=? ORDER BY seq", (run_id,))

    def recent_runs(self, limit=20):
        return self._rows("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,))

    # tickets / leads
    def add_ticket(self, run_id, severity, summary, is_demo=0):
        return self._insert(
            "INSERT INTO tickets(created,run_id,severity,summary,is_demo) VALUES(?,?,?,?,?)",
            (time.time(), run_id, severity, summary, is_demo))

    def tickets(self):
        return self._rows("SELECT * FROM tickets ORDER BY id DESC")

    def add_lead(self, run_id, name, email, business_type, need, timeline,
                 budget_band, recommendation, quote_total, is_demo=0):
        return self._insert(
            "INSERT INTO leads(created,run_id,name,email,business_type,need,timeline,budget_band,"
            "recommendation,quote_total,is_demo) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (time.time(), run_id, name, email, business_type, need, timeline,
             budget_band, recommendation, quote_total, is_demo))

    def leads(self):
        return self._rows("SELECT * FROM leads ORDER BY id DESC")

    # approvals
    def add_approval(self, run_id, kind, draft, critic_ok, reasons, is_demo=0):
        status = "pending" if critic_ok else "blocked"
        return self._insert(
            "INSERT INTO approvals(created,run_id,kind,draft,critic_ok,critic_reasons,status,is_demo)"
            " VALUES(?,?,?,?,?,?,?,?)",
            (time.time(), run_id, kind, draft, 1 if critic_ok else 0,
             json.dumps(reasons), status, is_demo))

    def approvals(self):
        return self._rows("SELECT * FROM approvals ORDER BY id DESC")

    def get_approval(self, approval_id):
        rows = self._rows("SELECT * FROM approvals WHERE id=?", (approval_id,))
        return rows[0] if rows else None

    def update_approval(self, approval_id, draft, critic_ok, reasons, status):
        self.conn.execute(
            "UPDATE approvals SET draft=?,critic_ok=?,critic_reasons=?,status=? WHERE id=?",
            (draft, 1 if critic_ok else 0, json.dumps(reasons), status, approval_id))
        self.conn.commit()

    def set_approval_status(self, approval_id, status):
        self.conn.execute("UPDATE approvals SET status=? WHERE id=?", (status, approval_id))
        self.conn.commit()

    # feedback / lessons / strategy
    def add_feedback(self, run_id, rating, note=""):
        if not 1 <= int(rating) <= 5:
            raise ValueError("rating must be 1-5")
        return self._insert("INSERT INTO feedback(created,run_id,rating,note) VALUES(?,?,?,?)",
                            (time.time(), run_id, int(rating), note))

    def feedback(self):
        return self._rows("SELECT * FROM feedback ORDER BY id DESC")

    def add_lesson(self, text, trigger_keywords, guidance, route_hint,
                   evidence_run_id, is_demo=0):
        if not evidence_run_id:
            raise ValueError("lessons require an evidence/source run id (false-memory guard)")
        return self._insert(
            "INSERT INTO lessons(created,text,trigger_keywords,guidance,route_hint,evidence_run_id,is_demo)"
            " VALUES(?,?,?,?,?,?,?)",
            (time.time(), text, json.dumps(trigger_keywords), guidance, route_hint,
             evidence_run_id, is_demo))

    def lessons(self, status=None):
        if status:
            return self._rows("SELECT * FROM lessons WHERE status=? ORDER BY id DESC", (status,))
        return self._rows("SELECT * FROM lessons ORDER BY id DESC")

    def set_lesson_status(self, lesson_id, status):
        self.conn.execute("UPDATE lessons SET status=? WHERE id=?", (status, lesson_id))
        self.conn.commit()

    def add_strategy_suggestion(self, text, evidence_run_id):
        return self._insert(
            "INSERT INTO strategy_suggestions(created,text,evidence_run_id) VALUES(?,?,?)",
            (time.time(), text, evidence_run_id))

    def strategy_suggestions(self):
        return self._rows("SELECT * FROM strategy_suggestions ORDER BY id DESC")

    # demo seed / reset
    def seed_demo(self):
        run_id = self.add_run("support", "[DEMO] Sample visitor question",
                              "[DEMO] Sample answer", 3, 120, "completed", is_demo=1)
        self.add_ticket(run_id, "medium", "[DEMO] Sample ticket — removable", is_demo=1)
        self.add_lead(run_id, "[DEMO] Sample Lead", "demo@example.invalid",
                      "cleaning company", "Campaign Landing Page", "this month",
                      "under $500", "Campaign Landing Page $249", 249, is_demo=1)
        self.add_approval(run_id, "follow-up",
                          "[DEMO] Sample follow-up draft. Nothing is sent.",
                          True, [], is_demo=1)
        self.add_lesson("[DEMO] Sample pending lesson", ["demo"],
                        "Sample guidance, inactive until approved.", None, run_id, is_demo=1)
        return run_id

    def reset_demo(self):
        counts = {}
        for table in ("tickets", "leads", "approvals", "lessons", "runs"):
            cur = self.conn.execute(f"DELETE FROM {table} WHERE is_demo=1")
            counts[table] = cur.rowcount
        self.conn.commit()
        return counts

    def stats(self):
        out = {}
        for table in ("runs", "messages", "tickets", "leads", "approvals",
                      "feedback", "lessons", "strategy_suggestions"):
            out[table] = self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        out["pending_approvals"] = self.conn.execute(
            "SELECT COUNT(*) FROM approvals WHERE status='pending'").fetchone()[0]
        out["blocked_approvals"] = self.conn.execute(
            "SELECT COUNT(*) FROM approvals WHERE status='blocked'").fetchone()[0]
        out["approved_lessons"] = self.conn.execute(
            "SELECT COUNT(*) FROM lessons WHERE status='approved'").fetchone()[0]
        row = self.conn.execute(
            "SELECT COALESCE(SUM(token_estimate),0), COALESCE(SUM(turns),0) FROM runs").fetchone()
        out["total_token_estimate"] = row[0]
        out["total_turns"] = row[1]
        return out
