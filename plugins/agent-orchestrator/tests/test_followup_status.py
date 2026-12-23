from __future__ import annotations

from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cli_agent_job as jobs
import dashboard_server as dashboard


class FollowupStatusTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name) / "workspace"
        self.workspace.mkdir()
        env = patch.dict(os.environ, {
            "AGENT_ORCHESTRATOR_HOME": str(Path(self.temp.name) / "state"),
        })
        env.start()
        self.addCleanup(env.stop)
        # All attempts are local JSON fixtures; no executor is started.
        self.plan = {"plan_id": "followup-plan", "workspace": str(self.workspace),
                     "complete": True, "items": [{"id": "item-001", "title": "Fix",
                     "state": "done", "job_ids": ["original", "repair"]}]}
        self.save_plan()
        self.attempt("original", "scope_violated")
        self.attempt("repair", "succeeded", "accepted")

    def save_plan(self):
        jobs.write_json(jobs.plan_dir("followup-plan", must_exist=False) / "plan.json", self.plan)

    def attempt(self, job_id, state, verdict=None):
        path = jobs.job_dir(job_id, must_exist=False)
        jobs.write_json(path / "meta.json", {
            "job_id": job_id, "workspace": str(self.workspace), "cli": "fixture",
            "plan_id": "followup-plan", "checklist_item": "item-001",
            "created_at": "2026-12-10T00:00:00+00:00",
        })
        jobs.write_json(path / "result.json", {"state": state,
            "scope_violations": ["out-of-scope path changed: outside.txt"] if state == "scope_violated" else [],
            "usage_summary": {"total_tokens": 10}})
        if verdict:
            jobs.write_json(path / "review.json", {"verdict": verdict, "tests": ["fixture: passed"]})
        return jobs.get_status(path, details=False)

    def checkpoint(self):
        stream = io.StringIO()
        args = jobs.build_parser().parse_args(["plan-checkpoint", "followup-plan", "--json"])
        with redirect_stdout(stream):
            self.assertEqual(args.func(args), 0)
        return json.loads(stream.getvalue())

    def test_completed_repair_resolves_failures_without_changing_execution_or_review(self):
        for state, verdict in (("scope_violated", None), ("failed", None),
                               ("succeeded", "repair_required"), ("succeeded", "rejected")):
            with self.subTest(state=state, verdict=verdict):
                original = self.attempt("original", state, verdict)
                self.assertEqual(jobs.resolving_job_id(original), "repair")
                self.assertEqual(jobs.get_status(jobs.job_dir("original"), details=False), original)

    def test_done_item_without_an_accepted_successor_still_requires_repair(self):
        self.attempt("repair", "succeeded", "repair_required")
        original = jobs.get_status(jobs.job_dir("original"), details=False)
        self.assertIsNone(jobs.resolving_job_id(original))
        self.assertIn({"job_id": "original", "action": "repair"}, self.checkpoint()["coordinator_actions"])

    def test_reopened_item_does_not_hide_its_failures(self):
        self.plan["items"][0]["state"] = "in_progress"
        self.save_plan()
        self.assertIsNone(jobs.resolving_job_id(jobs.get_status(jobs.job_dir("original"))))

    def test_earlier_acceptance_does_not_resolve_a_later_failure(self):
        self.plan["items"][0]["job_ids"].reverse()
        self.save_plan()
        self.assertIsNone(jobs.resolving_job_id(jobs.get_status(jobs.job_dir("original"))))

    def test_unlinked_job_is_not_treated_as_resolved(self):
        status = jobs.get_status(jobs.job_dir("original"))
        status.pop("plan_id")
        self.assertIsNone(jobs.resolving_job_id(status))
        self.plan["items"][0]["job_ids"] = ["repair"]
        self.save_plan()
        self.assertIsNone(jobs.resolving_job_id(jobs.get_status(jobs.job_dir("original"))))

    def test_checkpoint_excludes_resolved_followups_but_keeps_history_and_usage(self):
        output = self.checkpoint()
        self.assertEqual(output["coordinator_actions"], [])
        self.assertEqual(output["resolved_jobs"][0]["job_id"], "original")
        self.assertEqual(output["resolved_jobs"][0]["execution_state"], "scope_violated")
        self.assertEqual(output["resolved_jobs"][0]["resolved_by_job_id"], "repair")
        self.assertEqual(output["usage_summary"]["total_tokens"], 20)

    def test_dashboard_removes_resolved_repairs_from_attention_and_review_queue(self):
        self.attempt("original", "succeeded", "repair_required")
        state = dashboard.DashboardState()
        with patch.object(state, "changed_files", return_value=[]):
            project = state.overview()["projects"][0]
            row, _ = state.job(jobs.job_dir("original"))
        self.assertEqual(row["state"], "repair_required")
        self.assertEqual(row["review_state"], "repair_required")
        self.assertEqual(row["resolved_by_job_id"], "repair")
        self.assertFalse(row["attention_required"])
        self.assertEqual(project["review_queue"], 0)
        self.assertEqual(project["completed"], 1)


if __name__ == "__main__":
    unittest.main()
