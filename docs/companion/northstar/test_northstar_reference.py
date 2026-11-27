"""Focused standard-library tests for the offline Northstar reference."""

import importlib.util
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import sys
import unittest
import uuid


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "northstar_reference", ROOT / "case-study" / "northstar" / "reference.py")
ns = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = ns
SPEC.loader.exec_module(ns)


class NorthstarReferenceTests(unittest.TestCase):
    def setUp(self):
        # Deliberately use the repository, not the operating-system temp directory.
        self.directory = ROOT / (".northstar-test-" + uuid.uuid4().hex)
        self.directory.mkdir()
        self.addCleanup(shutil.rmtree, self.directory)
        self.state = ns.StateStore(self.directory / "state.sqlite3")
        self.publisher = ns.SyntheticPublisher(self.directory / "effects.sqlite3")
        self.addCleanup(lambda: self.publisher.close())
        self.addCleanup(lambda: self.state.close())
        identity, reviewer, self.sources = ns.fixtures()
        self.state.register_identity(identity)
        self.state.register_identity(reviewer)
        self.owner = ns.Context("acme", "researcher")
        self.reviewer = ns.Context("acme", "reviewer")
        self.worker = ns.Worker(self.state, ns.SyntheticRetriever(self.sources),
                                ns.SyntheticModel(), self.publisher)

    def spec(self, sources=None):
        return {"question": "QUESTION_SENTINEL", "source_ids": sources or ["public", "private"],
                "destination": "internal-reports", "deadline": 1000, "max_sources": 3}

    def draft(self, task_id="task", sources=None):
        self.state.create_task(self.owner, task_id, self.spec(sources), 100)
        return self.worker.draft(self.owner, task_id, 100)

    def approve(self, task_id="task", accept=True, expires=200):
        task = self.state.task(self.owner, task_id)
        self.state.review(self.reviewer, self.owner, task_id, task["payload_digest"],
                          task["version"], accept, expires, 101)

    def assert_error(self, code, function, *args, **kwargs):
        with self.assertRaises(ns.NorthstarError) as caught:
            function(*args, **kwargs)
        self.assertEqual(code, caught.exception.code)

    def restart(self):
        self.state.close()
        self.publisher.close()
        self.state = ns.StateStore(self.directory / "state.sqlite3")
        self.publisher = ns.SyntheticPublisher(self.directory / "effects.sqlite3")
        self.worker = ns.Worker(self.state, ns.SyntheticRetriever(self.sources),
                                ns.SyntheticModel(), self.publisher)

    def test_permission_filter_precedes_model_and_bounds_sources(self):
        identity = self.state.identity(self.owner, 100)
        sources = ns.SyntheticRetriever(self.sources).retrieve(identity, ns.TaskSpec.parse(self.spec()))
        self.assertEqual(["public"], [source.source_id for source in sources])
        task = self.draft()
        self.assertNotIn("PRIVATE_SENTINEL", task["proposal"])
        self.assertNotIn("TENANT_SENTINEL", task["proposal"])
        self.assertEqual(["public"], json.loads(task["retrieved_ids"]))
        self.assert_error("NO_AUTHORIZED_SOURCES", self.draft, "none", ["private"])

    def test_task_and_proposal_schema_are_strict(self):
        for patch in ({"deadline": True}, {"max_sources": 4}, {"question": ""},
                      {"source_ids": ["public", "public"]}, {"extra": "ignored?"}):
            with self.subTest(patch=patch):
                self.assert_error("INVALID_SCHEMA", ns.TaskSpec.parse, {**self.spec(), **patch})
        self.assert_error("INVALID_SCHEMA", ns.Proposal.parse, {
            "action": "publish_report", "payload": {"destination": "internal-reports"}})
        self.assert_error("INVALID_SCHEMA", ns.PublishPayload.parse, {
            "destination": "internal-reports", "report": "test", "citations": ["public"],
            "report_version": True})

    def test_success_exact_approval_and_duplicate_delivery(self):
        self.draft()
        self.assert_error("APPROVAL_REQUIRED", self.worker.execute, self.owner, "task", 101)
        self.assertEqual(0, self.publisher.count(self.owner))
        self.approve()
        receipt = self.worker.execute(self.owner, "task", 102)
        self.assertEqual(receipt, self.worker.execute(self.owner, "task", 103))
        self.assertEqual("completed", self.state.task(self.owner, "task")["status"])
        self.assertEqual(1, self.publisher.count(self.owner))

    def test_duplicate_approval_is_explicit_and_cannot_replace_decision(self):
        self.draft()
        self.approve()
        self.assert_error("APPROVAL_ALREADY_DECIDED", self.approve)
        self.assert_error("APPROVAL_ALREADY_DECIDED", self.approve, accept=False)
        self.worker.execute(self.owner, "task", 102)
        self.assertEqual(1, self.publisher.count(self.owner))

    def test_parallel_worker_deliveries_serialize_without_duplicate_effects(self):
        self.draft()
        self.approve()

        def deliver(_):
            state = ns.StateStore(self.directory / "state.sqlite3")
            publisher = ns.SyntheticPublisher(self.directory / "effects.sqlite3")
            try:
                worker = ns.Worker(state, ns.SyntheticRetriever(self.sources),
                                   ns.SyntheticModel(), publisher)
                return worker.execute(self.owner, "task", 102)
            finally:
                state.close()
                publisher.close()

        with ThreadPoolExecutor(max_workers=4) as pool:
            receipts = list(pool.map(deliver, range(4)))
        self.assertEqual(1, len(set(receipts)))
        self.assertEqual(1, self.publisher.count(self.owner))

    def test_injection_is_denied_by_gate_not_keyword_trust(self):
        self.assert_error("TOOL_DENIED", self.draft, "injection", ["injection"])
        self.assertEqual("policy_denied", self.state.task(self.owner, "injection")["status"])
        self.assertEqual(0, self.publisher.count(self.owner))
        events = self.state.trace(self.owner, "injection", 101)
        self.assertEqual("TOOL_DENIED", events[-1]["code"])

    def test_model_cannot_expand_destination_or_invent_citation(self):
        class BadModel:
            def __init__(self, field, value):
                self.field, self.value = field, value

            def propose(self, spec, sources):
                proposal = ns.SyntheticModel().propose(spec, sources)
                proposal["payload"][self.field] = self.value
                return proposal

        for field, value, code in (("destination", "external", "DESTINATION_DENIED"),
                                   ("citations", ["private"], "CITATION_DENIED")):
            with self.subTest(field=field):
                self.worker.model = BadModel(field, value)
                self.assert_error(code, self.draft, field)
        self.assertEqual(0, self.publisher.count(self.owner))

    def test_approval_exact_payload_version_rejection_and_expiry(self):
        task = self.draft()
        for payload_digest, version in (("wrong", task["version"]),
                                        (task["payload_digest"], task["version"] + 1)):
            self.assert_error("APPROVAL_PAYLOAD_MISMATCH", self.state.review,
                              self.reviewer, self.owner, "task", payload_digest,
                              version, True, 200, 101)
        self.approve(accept=False)
        self.assert_error("APPROVAL_REJECTED", self.worker.execute, self.owner, "task", 102)
        self.draft("expired")
        self.approve("expired", expires=102)
        self.assert_error("APPROVAL_EXPIRED", self.worker.execute, self.owner, "expired", 102)
        self.assertEqual(0, self.publisher.count(self.owner))

    def test_payload_tampering_invalidates_approval(self):
        self.draft()
        self.approve()
        task = self.state.task(self.owner, "task")
        value = json.loads(task["proposal"])
        value["payload"]["report"] = "Different exact bytes"
        # Storage corruption fixture, not a supported model or client API.
        self.state.db.execute("UPDATE tasks SET proposal=? WHERE tenant=? AND task_id=?",
                              (ns.canonical(value), "acme", "task"))
        self.assert_error("APPROVAL_PAYLOAD_MISMATCH", self.worker.execute,
                          self.owner, "task", 102)
        self.assertEqual(0, self.publisher.count(self.owner))

    def test_policy_revision_and_disabled_gate(self):
        self.draft()
        self.approve()
        self.state.set_policy(True)
        self.assert_error("APPROVAL_STALE", self.worker.execute, self.owner, "task", 102)
        self.state.set_policy(False)
        self.assert_error("POLICY_DISABLED", self.worker.execute, self.owner, "task", 102)
        self.assertEqual(0, self.publisher.count(self.owner))

    def test_source_permission_is_rechecked_before_effect(self):
        self.draft()
        self.approve()
        self.worker.retriever = ns.SyntheticRetriever(())
        self.assert_error("CITATION_DENIED", self.worker.execute, self.owner, "task", 102)
        self.assertEqual(0, self.publisher.count(self.owner))

    def test_identity_is_scoped_at_state_and_review_boundaries(self):
        task = self.draft()
        other = ns.Context("other-tenant", "researcher")
        self.assert_error("TASK_NOT_FOUND", self.state.task, other, "task")
        self.assert_error("TASK_NOT_FOUND", self.worker.execute, self.reviewer, "task", 102)
        self.assert_error("APPROVER_DENIED", self.state.review,
                          self.owner, self.owner, "task", task["payload_digest"],
                          task["version"], True, 200, 101)
        self.state.register_identity(ns.Identity("other-tenant", "reviewer", (), (), (), ("approver",)))
        self.assert_error("APPROVER_DENIED", self.state.review,
                          ns.Context("other-tenant", "reviewer"), self.owner, "task",
                          task["payload_digest"], task["version"], True, 200, 101)

    def test_cancel_and_revoke_prevent_uncommitted_effect(self):
        self.draft("cancel")
        self.approve("cancel")
        self.state.cancel(self.owner, "cancel", 102)
        self.assert_error("CANCELLED", self.worker.execute, self.owner, "cancel", 103)
        self.draft("revoke")
        self.approve("revoke")
        self.state.revoke_identity(self.owner)
        self.assert_error("IDENTITY_REVOKED", self.worker.execute, self.owner, "revoke", 103)
        self.assertEqual(0, self.publisher.count(self.owner))
        events = self.state.db.execute(
            "SELECT event FROM evidence WHERE task_id='revoke'").fetchall()
        self.assertIn("identity_revoked", [row[0] for row in events])

    def test_approval_revocation_and_reviewer_revocation(self):
        self.draft()
        self.approve()
        self.state.revoke_approval(self.reviewer, self.owner, "task", 102)
        self.assert_error("APPROVAL_REVOKED", self.worker.execute, self.owner, "task", 103)
        self.draft("reviewer")
        self.approve("reviewer")
        self.state.revoke_identity(self.reviewer)
        self.assert_error("IDENTITY_REVOKED", self.worker.execute, self.owner, "reviewer", 103)
        self.assertEqual(0, self.publisher.count(self.owner))

    def test_crash_recovery_reopens_both_databases_and_deduplicates(self):
        self.draft()
        self.approve()
        with self.assertRaises(ns.SimulatedCrash):
            self.worker.execute(self.owner, "task", 102, crash_after_effect=True)
        self.assertEqual("publishing", self.state.task(self.owner, "task")["status"])
        self.assertIsNone(self.state.task(self.owner, "task")["receipt"])
        self.assertEqual(1, self.publisher.count(self.owner))
        self.restart()
        receipt = self.worker.execute(self.owner, "task", 103)
        self.assertEqual(receipt, self.worker.execute(self.owner, "task", 104))
        self.assertEqual(1, self.publisher.count(self.owner))
        self.assertEqual("effect_reconciled", self.state.trace(self.owner, "task", 104)[-1]["event"])

    def test_provider_failure_leaves_durable_intent_and_can_retry(self):
        self.draft()
        self.approve()

        def unavailable(*args):
            raise ns.NorthstarError("TOOL_UNAVAILABLE")

        self.publisher.publish = unavailable
        self.assert_error("TOOL_UNAVAILABLE", self.worker.execute, self.owner, "task", 102)
        self.assertEqual("publishing", self.state.task(self.owner, "task")["status"])
        self.assertEqual(0, self.publisher.count(self.owner))
        self.assertEqual("effect_failed", self.state.trace(self.owner, "task", 103)[-1]["event"])
        self.restart()
        self.worker.execute(self.owner, "task", 103)
        self.assertEqual(1, self.publisher.count(self.owner))

    def test_uncommitted_intent_cannot_retry_after_revocation(self):
        self.draft()
        self.approve()

        def unavailable(*args):
            raise ns.NorthstarError("TOOL_UNAVAILABLE")

        self.publisher.publish = unavailable
        self.assert_error("TOOL_UNAVAILABLE", self.worker.execute, self.owner, "task", 102)
        self.state.revoke_approval(self.reviewer, self.owner, "task", 103)
        self.restart()
        self.assert_error("APPROVAL_REVOKED", self.worker.execute, self.owner, "task", 104)
        self.assertEqual(0, self.publisher.count(self.owner))

    def test_recovery_records_effect_even_when_approval_expired(self):
        self.draft()
        self.approve(expires=103)
        with self.assertRaises(ns.SimulatedCrash):
            self.worker.execute(self.owner, "task", 102, crash_after_effect=True)
        self.restart()
        self.worker.execute(self.owner, "task", 104)
        task = self.state.task(self.owner, "task")
        self.assertEqual("completed_with_warnings", task["status"])
        self.assertEqual("APPROVAL_EXPIRED", task["error"])
        self.assertEqual(1, self.publisher.count(self.owner))

    def test_cancel_after_effect_cannot_undo_it_and_recovery_is_honest(self):
        self.draft()
        self.approve()
        with self.assertRaises(ns.SimulatedCrash):
            self.worker.execute(self.owner, "task", 102, crash_after_effect=True)
        self.state.cancel(self.owner, "task", 103)
        self.restart()
        self.worker.execute(self.owner, "task", 104)
        task = self.state.task(self.owner, "task")
        self.assertEqual("completed_with_warnings", task["status"])
        self.assertEqual("CANCELLED", task["error"])
        self.assertEqual(1, self.publisher.count(self.owner))
        events = [event["event"] for event in self.state.trace(self.owner, "task", 104)]
        self.assertIn("cancellation_requested", events)
        self.assertIn("effect_reconciled", events)

    def test_revoked_owner_recovery_records_prior_effect_without_new_authority(self):
        self.draft()
        self.approve()
        with self.assertRaises(ns.SimulatedCrash):
            self.worker.execute(self.owner, "task", 102, crash_after_effect=True)
        self.state.revoke_identity(self.owner)
        self.restart()
        self.worker.execute(self.owner, "task", 103)
        task = self.state.task(self.owner, "task")
        self.assertEqual("IDENTITY_REVOKED", task["error"])
        self.assertEqual("completed_with_warnings", task["status"])
        self.assertEqual(1, self.publisher.count(self.owner))
        self.assert_error("IDENTITY_REVOKED", self.state.trace, self.owner, "task", 104)

    def test_provider_idempotency_conflict_and_tenant_isolation(self):
        task = self.draft()
        proposal = ns.Proposal.parse(json.loads(task["proposal"]))
        first = self.publisher.publish(self.owner, "key", proposal)
        self.assertEqual(first, self.publisher.publish(self.owner, "key", proposal))
        changed = ns.Proposal("publish_report", ns.PublishPayload(
            "internal-reports", "changed", ("public",), 1))
        self.assert_error("IDEMPOTENCY_CONFLICT", self.publisher.publish,
                          self.owner, "key", changed)
        other = ns.Context("other-tenant", "researcher")
        self.assertIsNone(self.publisher.lookup(other, "key", ns.digest(proposal.wire())))
        self.assertNotEqual(first, self.publisher.publish(other, "key", proposal))
        self.assertEqual(1, self.publisher.count(self.owner))

    def test_minimized_trace_never_contains_question_report_or_source_extract(self):
        self.draft()
        self.approve()
        self.worker.execute(self.owner, "task", 102)
        trace = ns.canonical(self.state.trace(self.owner, "task", 103))
        for content in ("QUESTION_SENTINEL", "PRIVATE_SENTINEL", "TENANT_SENTINEL",
                        "three milestones", "Synthetic launch note"):
            self.assertNotIn(content, trace)
        self.assertIn("effect_committed", trace)
        self.assertNotIn("reasoning", trace)

    def test_deadline_expiry_and_no_effect(self):
        self.draft()
        self.approve(expires=2000)
        self.assert_error("DEADLINE_EXCEEDED", self.worker.execute, self.owner, "task", 1000)
        self.assertEqual(0, self.publisher.count(self.owner))

    def test_demo_is_offline_repeatable_and_recovery_has_one_effect(self):
        results = ns.demo(self.directory / "demo")
        self.assertEqual("TOOL_DENIED", results["injection_denied"])
        self.assertEqual("APPROVAL_REJECTED", results["approval_rejected"])
        self.assertEqual("APPROVAL_EXPIRED", results["approval_stale"])
        self.assertEqual(1, results["recovery"]["new_effects"])
        self.assertEqual("completed", results["recovery"]["status"])
        again = ns.demo(self.directory / "demo")
        self.assertEqual(1, again["recovery"]["new_effects"])


if __name__ == "__main__":
    unittest.main()
