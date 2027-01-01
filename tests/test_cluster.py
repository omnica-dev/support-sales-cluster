import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from support_sales.critic import check_draft
from support_sales.llm_adapter import LLMNotLiveError, OfflineAdapter
from support_sales.orchestrator import Cluster


class ClusterTests(unittest.TestCase):
    def setUp(self):
        self.c = Cluster(db_path=":memory:")

    def test_sales_routing_and_exact_pricing(self):
        r = self.c.run("How much is a landing page for my cleaning company this month? Budget under $600.")
        self.assertEqual(r["route"], "sales")
        self.assertIn("$249", r["answer"])
        self.assertEqual(r["quote"], [("Campaign Landing Page", 249)])
        self.assertIsNotNone(r["lead_id"])
        self.assertFalse(r["sent"])

    def test_bundled_landing_pricing_exact(self):
        r = self.c.run("I need a website and a campaign landing page bundle, what is the cost?")
        amounts = [a for _, a in r["quote"]]
        self.assertEqual(amounts, [149, 499])

    def test_tool_app_pricing_and_pilot(self):
        r = self.c.run("I want a custom app tool for my clinic, how much?")
        self.assertIn("$999", r["answer"])
        self.assertIn("14-day pilot", r["answer"])
        self.assertIn("$49/mo/location", r["answer"])

    def test_support_routing_ticket_severity_citation(self):
        r = self.c.run("My site is not working and shows an error, urgent — help with support.")
        self.assertEqual(r["route"], "support")
        self.assertIsNotNone(r["ticket_id"])
        self.assertIn("[Source: kb:", r["answer"])
        ticket = self.c.store.tickets()[0]
        self.assertEqual(ticket["severity"], "high")

    def test_unknown_escalates_honestly(self):
        r = self.c.run("What is the weather on Mars tomorrow?")
        self.assertEqual(r["route"], "unknown")
        self.assertIn("I don't know", r["answer"])
        self.assertIn("asearerdev@gmail.com", r["answer"])
        self.assertIsNotNone(r["ticket_id"])

    def test_compliance_question_no_certification_claim(self):
        r = self.c.run("Are you HIPAA certified?")
        self.assertIn("does not claim compliance certification", r["answer"])
        self.assertNotIn("we are certified", r["answer"].lower())

    def test_critic_blocks_bad_claims(self):
        for bad in ["We are HIPAA certified and fully compliant!",
                    "Guaranteed results for thousands of customers!",
                    "Act now, limited time only!",
                    "Special price just $123 today."]:
            verdict = check_draft(bad, self.c.allowed_prices)
            self.assertFalse(verdict["ok"], bad)
            self.assertTrue(verdict["reasons"])

    def test_critic_allows_negation_and_published_price(self):
        verdict = check_draft(
            "We are not certified. Starter Site is $499, care plans $49/$79/$99.",
            self.c.allowed_prices)
        self.assertTrue(verdict["ok"], verdict)

    def test_blocked_draft_cannot_be_approved_until_edited(self):
        run = self.c.run("How much is a starter website?")
        aid, verdict = self.c.queue_draft(run["run_id"], "follow-up",
                                          "We guarantee results, act now!")
        self.assertFalse(verdict["ok"])
        with self.assertRaises(ValueError):
            self.c.approve_draft(aid)
        fixed = self.c.edit_draft(aid, "Starter Site is $499. Happy to discuss scope.")
        self.assertTrue(fixed["ok"])
        self.c.approve_draft(aid)  # now allowed

    def test_approval_gate_no_unapproved_send(self):
        r = self.c.run("How much is a starter website?")
        with self.assertRaises(ValueError):
            self.c.simulate_send(r["approval_id"])
        self.c.approve_draft(r["approval_id"])
        out = self.c.simulate_send(r["approval_id"])
        self.assertTrue(out["simulated"])
        self.assertFalse(out["sent"])

    def test_rejected_draft_cannot_send(self):
        r = self.c.run("How much is a starter website?")
        self.c.reject_draft(r["approval_id"])
        with self.assertRaises(ValueError):
            self.c.simulate_send(r["approval_id"])

    def test_lesson_needs_evidence_and_approval_then_retrieval_effect(self):
        seed = self.c.run("How much is a landing page?")
        with self.assertRaises(ValueError):
            self.c.propose_lesson("x", ["grooming"], "y", "sales", None)
        lid = self.c.propose_lesson(
            "Grooming visitors asking about pages are sales leads.",
            ["grooming"], "Mention the $149 bundled landing page when they also need a site.",
            "sales", seed["run_id"])
        before = self.c.run("My grooming shop page needs work")
        self.assertNotIn(lid, before["lessons_applied"])
        self.c.approve_lesson(lid)
        after = self.c.run("My grooming shop page needs work")
        self.assertIn(lid, after["lessons_applied"])
        self.assertEqual(after["route"], "sales")
        self.assertIn("bundled landing page", after["answer"])

    def test_feedback_low_rating_creates_suggestion_not_auto_apply(self):
        r = self.c.run("How much is a starter website?")
        self.c.record_feedback(r["run_id"], 1, "too vague")
        suggestions = self.c.store.strategy_suggestions()
        self.assertTrue(any("never auto-applied" in s["text"] for s in suggestions))
        self.assertEqual(suggestions[0]["status"], "pending")

    def test_turn_and_cost_limits(self):
        tiny = Cluster(db_path=":memory:", max_turns=3, max_token_estimate=10)
        r = tiny.run("How much is a landing page for my cleaning company this month?")
        self.assertLessEqual(r["turns"], 3)
        self.assertIn(r["stopped_reason"], ("turn-limit", "cost-limit"))

    def test_sensitive_data_redacted(self):
        r = self.c.run("Support help: my password=hunter2 and site is broken")
        self.assertTrue(r["sensitive_redacted"])
        stored = json.dumps(self.c.store.recent_runs())
        self.assertNotIn("hunter2", stored)

    def test_persistence_across_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = os.path.join(tmp, "c.db")
            c1 = Cluster(db_path=db)
            r = c1.run("How much is a business website with booking?")
            c1.store.conn.close()
            c2 = Cluster(db_path=db)
            self.assertEqual(c2.store.stats()["runs"], 1)
            self.assertEqual(c2.store.leads()[0]["id"], r["lead_id"])
            self.assertTrue(c2.store.messages_for_run(r["run_id"]))

    def test_demo_seed_labeled_and_resettable(self):
        self.c.store.seed_demo()
        self.assertTrue(all(t["is_demo"] for t in self.c.store.tickets()))
        removed = self.c.store.reset_demo()
        self.assertGreaterEqual(removed["tickets"], 1)
        self.assertEqual(self.c.store.tickets(), [])

    def test_llm_adapter_is_not_live(self):
        adapter = OfflineAdapter()
        self.assertFalse(adapter.live)
        with self.assertRaises(LLMNotLiveError):
            adapter.generate("hello")

    def test_catalog_facts_exact(self):
        r = self.c.run("Tell me about your catalog and products")
        self.assertIn("44 built", r["answer"] + json.dumps(self.c.kb))
        self.assertEqual(self.c.kb["catalog"]["built"], 32)
        self.assertEqual(self.c.kb["catalog"]["roadmap"], 29)
        self.assertEqual(len(self.c.kb["catalog"]["departments"]), 7)

    def test_transcript_has_all_bots(self):
        r = self.c.run("How much is a landing page?")
        senders = {m["sender"] for m in r["transcript"]}
        for bot in ("Intake/Router", "Sales Qualifier", "Claims Critic",
                    "Memory-Keeper", "Follow-up Drafter"):
            self.assertIn(bot, senders)


if __name__ == "__main__":
    unittest.main()
