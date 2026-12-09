from __future__ import annotations

from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import cli_agent_job as jobs


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        env = patch.dict(os.environ, {"AGENT_ORCHESTRATOR_HOME": str(self.root / "state"),
                                      "GIT_CONFIG_COUNT": "0"})
        env.start()
        self.addCleanup(env.stop)
        self.config = self.root / "agents.json"
        program = "import os,sys; from pathlib import Path; sys.stdin.read(); Path('worker-result.txt').write_text(os.environ.get('ROUTER_FIXTURE','missing')); print('fixture executed')"
        profile = {"argv": [sys.executable, "-c", program], "prompt_transport": "stdin",
                   "model_args": ["--model", "{model}"], "env": {"ROUTER_FIXTURE": "preserved"}}
        self.document = {"agents": {
            "qoder": {**profile, "models": ["Efficient"]},
            "workbuddy": {**profile, "models": ["fixture-free"], "reasoning_effort_args": ["--effort", "{reasoning_effort}"]},
            "antigravity": {**profile, "models": ["gemini-fixture-low", "gemini-fixture-high", "gemini-fixture-xhigh"],
                            "reasoning_effort_args": ["--effort", "{reasoning_effort}"]},
            "codex-cli": {**profile, "models": ["gpt-5.6-terra", "gpt-6-astra"]},
        }, "automatic_routing": {"enabled": True,
            "clis": ["workbuddy", "qoder", "antigravity", "codex-cli"],
            "fixed_effort": {"workbuddy": "max"}}}
        self.config.write_text(json.dumps(self.document), encoding="utf-8")
        self.task = self.root / "task.md"
        self.write_task("实现后端数据接口")

    def write_task(self, objective):
        bodies = {"Objective": objective, "Constraints": "Do not change auth or permissions.",
                  "Scope": "Only worker-result.txt in the fixture workspace."}
        self.task.write_text("\n\n".join(f"# {section}\n{bodies.get(section, 'Fixture details.')}"
                            for section in jobs.REQUIRED_TASK_SECTIONS), encoding="utf-8")

    def args(self, *extra):
        return jobs.build_parser().parse_args(["dispatch", "--workspace", str(self.workspace),
            "--task-file", str(self.task), "--config", str(self.config), "--no-notify", "--json", *extra])

    def run_command(self, args):
        stream = io.StringIO()
        with redirect_stdout(stream):
            self.assertEqual(args.func(args), 0)
        return json.loads(stream.getvalue())

    def policy(self, task_type="backend", risk="medium"):
        return jobs.automatic_executor_policy("cost-first", risk,
            jobs.load_profiles(self.config), task_type, self.document["automatic_routing"])

    def save_plan(self, items, allowed=None):
        path = jobs.plan_dir("fixture-plan", must_exist=False)
        path.mkdir(parents=True, exist_ok=True)
        jobs.write_json(path / "plan.json", {"plan_id": "fixture-plan", "workspace": str(self.workspace),
            "goal": {"strategy": "cost-first", "risk": "medium"},
            "executor_policy": {"allowed": allowed or self.policy()["allowed"]}, "items": items})
        return path / "plan.json"

    def test_profiles_preserve_existing_env_and_context_configuration(self):
        raw = dict(self.document["agents"]["codex-cli"], context_policy="codex_catalog_max",
                   context_limits={"gpt-5.6-terra": {"max_context_window": 100000, "effective_context_window_percent": 95}})
        profile = jobs.validate_profile("codex-cli", raw)
        command, _ = jobs.build_command(profile, self.workspace, self.task, "gpt-5.6-terra",
                                        None, None, None, None)
        self.assertEqual(profile["env"], {"ROUTER_FIXTURE": "preserved"})
        self.assertIn("model_context_window=100000", command)
        self.assertIn("model_auto_compact_token_limit=95000", command)

    def test_configured_pool_keeps_external_clis_and_fixed_effort(self):
        allowed = self.policy()["allowed"]
        self.assertEqual({entry["cli"] for entry in allowed}, {"qoder", "workbuddy", "antigravity", "codex-cli"})
        self.assertEqual(next(entry for entry in allowed if entry["cli"] == "workbuddy")["reasoning_effort"], "max")
        self.assertNotIn("gpt-6-astra", [entry["model"] for entry in allowed])
        self.assertTrue(all(entry["authorization_source"] == "configured_automatic_routing" for entry in allowed))

    def test_affinity_changes_selection_for_different_task_types(self):
        for kind, cli in [("backend", "qoder"), ("frontend", "antigravity"), ("documentation", "workbuddy")]:
            with self.subTest(kind=kind):
                self.assertEqual(self.policy(kind)["allowed"][0]["cli"], cli)

    def test_busy_executors_change_the_recommendation(self):
        self.assertEqual(self.policy()["allowed"][0]["cli"], "qoder")
        with patch.object(jobs, "active_executor_counts", return_value={"qoder": 3}):
            self.assertEqual(self.policy()["allowed"][0]["cli"], "workbuddy")

    def test_routing_uses_metadata_without_replaying_provider_logs(self):
        path = jobs.job_dir("owned-history", must_exist=False)
        path.mkdir(parents=True)
        jobs.write_json(path / "meta.json", {"job_id": "owned-history", "cli": "qoder", "model": "Efficient",
                        "created_at": jobs.utc_now(), "worker_pid": os.getpid()})
        (path / "stdout.log").write_text("Provider log contents are irrelevant to routing.")
        with patch.object(jobs, "usage_summary", side_effect=AssertionError("routing replayed provider logs")):
            self.assertEqual(jobs.active_executor_counts()["qoder"], 1)
            self.assertTrue(self.policy()["allowed"])

    def test_adaptive_depth_uses_existing_model_ids(self):
        for risk, suffix in [("low", "low"), ("medium", "high"), ("high", "xhigh")]:
            with self.subTest(risk=risk):
                selected = next(entry for entry in self.policy("frontend", risk)["allowed"] if entry["cli"] == "antigravity")
                self.assertEqual(selected["model"], "gemini-fixture-" + suffix)
                self.assertEqual(selected["reasoning_effort"], suffix)

    def test_dry_run_classifies_objective_without_constraint_false_positives(self):
        decision = self.run_command(self.args("--dry-run"))
        self.assertEqual(decision["task_type"], "backend")
        self.assertEqual(decision["recommended"]["cli"], "qoder")
        self.assertFalse(jobs.state_home().exists())
        self.write_task("Write a documentation report")
        self.assertEqual(self.run_command(self.args("--dry-run"))["task_type"], "documentation")

    def test_planning_stays_with_codex_and_does_not_launch_a_job(self):
        self.write_task("规划下一阶段的部署方案")
        result = self.run_command(self.args())
        self.assertEqual(result["action"], "coordinate")
        self.assertEqual(result["execution_owner"], "codex")
        self.assertFalse(jobs.state_home().exists())

    def test_owner_override_preserves_an_explicit_delegation(self):
        self.write_task("Review the documentation")
        result = self.run_command(self.args("--owner", "executor", "--dry-run"))
        self.assertEqual(result["action"], "delegate")

    def test_explicit_cli_and_model_are_preserved(self):
        result = self.run_command(self.args("--cli", "antigravity", "--model", "gemini-fixture-low", "--dry-run"))
        self.assertEqual(result["recommended"]["cli"], "antigravity")
        self.assertEqual(result["recommended"]["model"], "gemini-fixture-low")
        self.assertTrue(result["explicit_selection"])

    def test_requested_reasoning_control_is_kept_on_a_capable_cli(self):
        result = self.run_command(self.args("--reasoning-effort", "high", "--dry-run"))
        self.assertNotEqual(result["recommended"]["cli"], "qoder")
        self.assertTrue(any(entry["cli"] == "qoder" for entry in result["excluded"]))
        self.assertEqual(self.args("--reasoning-effort", "high").reasoning_effort, "high")

    def test_dispatch_never_widens_a_plans_approved_pool(self):
        allowed = [{"cli": "workbuddy", "model": "fixture-free", "display": "workbuddy=fixture-free"}]
        plan = self.save_plan([{"id": "item-001", "state": "pending", "job_ids": []}], allowed)
        before = plan.read_bytes()
        result = self.run_command(self.args("--plan-id", "fixture-plan", "--checklist-item", "item-001", "--dry-run"))
        self.assertEqual(result["recommended"]["cli"], "workbuddy")
        self.assertEqual(before, plan.read_bytes())
        with self.assertRaises(jobs.RunnerError):
            jobs.dispatch_decision(self.args("--plan-id", "fixture-plan", "--checklist-item", "item-001", "--cli", "qoder", "--dry-run"))

    def test_explicit_approved_frontier_entry_is_not_removed_from_locked_pool(self):
        allowed = [{"cli": "codex-cli", "model": "gpt-6-astra", "display": "codex-cli=gpt-6-astra", "expensive_user_approved": True}]
        self.save_plan([{"id": "item-001", "state": "pending", "job_ids": []}], allowed)
        result = self.run_command(self.args("--plan-id", "fixture-plan", "--checklist-item", "item-001", "--dry-run"))
        self.assertEqual(result["recommended"]["model"], "gpt-6-astra")

    def test_existing_attempt_is_monitored_without_duplicate_dispatch(self):
        self.save_plan([{"id": "item-001", "state": "in_progress", "job_ids": ["owned-fixture"]}])
        path = jobs.job_dir("owned-fixture", must_exist=False)
        path.mkdir(parents=True)
        jobs.write_json(path / "meta.json", {"job_id": "owned-fixture"})
        attempt = {"job_id": "owned-fixture", "cli": "qoder", "model": "Efficient", "execution_state": "running"}
        with patch.object(jobs, "get_status", return_value=attempt):
            result = self.run_command(self.args("--plan-id", "fixture-plan", "--checklist-item", "item-001"))
        self.assertEqual(result["action"], "monitor")
        self.assertEqual(result["existing_job"], "owned-fixture")

    def test_done_item_is_not_dispatched(self):
        self.save_plan([{"id": "item-001", "state": "done", "job_ids": []}])
        self.assertEqual(self.run_command(self.args("--plan-id", "fixture-plan", "--checklist-item", "item-001"))["action"], "complete")

    def test_newest_guidance_is_delivered_once_at_next_progress_event(self):
        path = jobs.job_dir("owned-fixture", must_exist=False)
        (path / "channel").mkdir(parents=True)
        jobs.write_json(path / "meta.json", {"job_id": "owned-fixture", "state": "running"})
        original = (path / "meta.json").read_bytes()
        parser = jobs.build_parser()
        self.run_command(parser.parse_args(["steer", "owned-fixture", "--text", "Use the old deadline"]))
        second = self.run_command(parser.parse_args(["steer", "owned-fixture", "--text", "负责人和截止日期以最新更正为准"]))
        self.assertEqual(second["state"], "queued")
        first_event = self.run_command(parser.parse_args(["event", "owned-fixture", "--phase", "testing", "--message", "next step"]))
        self.assertEqual(first_event["coordinator_guidance"]["version"], 2)
        self.assertEqual(first_event["coordinator_guidance"]["message"], "负责人和截止日期以最新更正为准")
        next_event = self.run_command(parser.parse_args(["event", "owned-fixture", "--phase", "done", "--message", "finished"]))
        self.assertNotIn("coordinator_guidance", next_event)
        self.assertEqual((path / "meta.json").read_bytes(), original)
        self.assertEqual(len([event for event in jobs.read_events(path) if event["type"] == "coordinator_guidance"]), 2)
        self.assertIsNotNone(jobs.get_status(path)["coordinator_guidance"]["delivered_at"])
        self.assertEqual(len([event for event in jobs.read_events(path) if event["type"] == "coordinator_guidance_delivered"]), 1)

    def test_dispatch_executes_only_the_owned_python_fixture_with_preserved_env(self):
        processes = []
        original_popen = jobs.subprocess.Popen

        def spawn(*args, **kwargs):
            process = original_popen(*args, **kwargs)
            processes.append(process)
            return process

        def reap():
            for process in processes:
                if process.poll() is None:
                    jobs.terminate_process_group(process.pid, force=True)
                process.wait(timeout=5)

        self.addCleanup(reap)
        with patch.object(jobs.subprocess, "Popen", side_effect=spawn):
            result = self.run_command(self.args())
        self.assertEqual(result["cli"], "qoder")
        self.assertEqual(result["dispatch_decision"]["task_type"], "backend")
        path = jobs.job_dir(result["job_id"])
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            for process in processes:
                process.poll()
            status = jobs.get_status(path)
            if status["execution_state"] not in {"starting", "running"} and not jobs.pid_alive(status.get("worker_pid")):
                break
            time.sleep(0.05)
        self.assertEqual(status["execution_state"], "succeeded")
        self.assertEqual(status["acceptance_state"], "awaiting_review")
        self.assertEqual((self.workspace / "worker-result.txt").read_text(), "preserved")
        self.assertTrue(any(event["type"] == "routing_decision" for event in jobs.read_events(path)))


if __name__ == "__main__":
    unittest.main()
