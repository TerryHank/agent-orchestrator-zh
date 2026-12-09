from contextlib import redirect_stdout
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import cli_agent_job as jobs


class HumanInboxTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        env = patch.dict(os.environ, {'AGENT_ORCHESTRATOR_HOME': str(self.root / 'state')})
        env.start()
        self.addCleanup(env.stop)
        self.workspace = self.root / 'project'
        self.workspace.mkdir()
        jobs.save_preferences({'workspace_mode': 'worktree', 'question_owner': 'user'})

    def job(self, name, *, question=None, state='pending', plan='one-plan', legacy=False):
        path = jobs.job_dir(name, must_exist=False)
        path.mkdir(parents=True)
        jobs.write_json(path / 'meta.json', {'job_id': name, 'cli': 'fixture-cli', 'role': 'fixture',
            'workspace': str(self.workspace), 'plan_id': plan, 'worker_pid': os.getpid(),
            'created_at': jobs.utc_now()})
        if question:
            folder = path / ('questions' if legacy else 'channel/questions')
            jobs.write_json(folder / 'q-fixture.json', {'id': 'q-fixture', 'state': state,
                'question': question, 'created_at': jobs.utc_now()})
        return path

    def invoke(self, *argv):
        args = jobs.build_parser().parse_args(argv)
        stream = io.StringIO()
        with redirect_stdout(stream):
            code = args.func(args)
        return code, json.loads(stream.getvalue())

    def test_all_question_sources_are_collected_without_answering(self):
        first = self.job('first', question='Which bundle?')
        second = self.job('second', question='Which seeds?', legacy=True)
        jobs.create_feedback(self.workspace, 'Start the run?', feedback_id='project-question', notify=False)
        before = {path: path.read_bytes() for root in (first, second) for path in root.rglob('*.json')}
        with patch.object(jobs, 'answer_worker_question', side_effect=AssertionError('must not answer')):
            code, inbox = self.invoke('inbox', '--json')
        self.assertEqual(code, 0)
        self.assertEqual(inbox['count'], 3)
        self.assertFalse(inbox['auto_answer'])
        self.assertEqual(inbox['question_owner'], 'user')
        self.assertEqual(len({item['inbox_id'] for item in inbox['items']}), 3)
        self.assertEqual({item['reply_route']['command'] for item in inbox['items']}, {'answer', 'answer-feedback'})
        self.assertTrue(all(path.read_bytes() == content for path, content in before.items()))

    def test_waiting_for_one_worker_relays_another_workers_question(self):
        current = self.job('current')
        pending = self.job('other', question='Please choose the candidate.')
        code, result = self.invoke('wait', 'current', '--timeout-seconds', '0.1', '--json')
        self.assertEqual(code, 3)
        self.assertEqual(result['job_id'], current.name)
        self.assertEqual(result['coordinator_action'], 'relay_to_user')
        self.assertEqual(result['pending_inputs'][0]['job_id'], pending.name)
        self.assertEqual(result['pending_inputs'][0]['question'], 'Please choose the candidate.')

    def test_manual_preference_preserves_existing_workspace_and_other_settings(self):
        jobs.save_preferences({'workspace_mode': 'project', 'unrelated_setting': 'keep'})
        _, result = self.invoke('preferences', '--question-owner', 'user', '--json')
        self.assertEqual(result['workspace_mode'], 'project')
        self.assertEqual(result['unrelated_setting'], 'keep')
        self.assertEqual(jobs.load_preferences()['question_owner'], 'user')

    def test_default_policy_lets_codex_triage_execution_details(self):
        with patch.object(jobs, 'preferences_path', return_value=self.root / 'unset.json'):
            self.assertEqual(jobs.load_preferences()['question_owner'], 'coordinator')

    def test_triage_policy_routes_worker_details_to_codex_and_project_decisions_to_user(self):
        self.invoke('preferences', '--question-owner', 'coordinator', '--json')
        self.job('execution', question='Which configured test command should I use?')
        jobs.create_feedback(self.workspace, 'Change the product scope?', feedback_id='decision', notify=False)
        with patch.object(jobs, 'answer_worker_question', side_effect=AssertionError('collector must not guess')):
            _, result = self.invoke('inbox', '--json')
        self.assertTrue(result['coordinator_can_answer_execution_details'])
        worker = next(item for item in result['items'] if item['source'] == 'worker')
        decision = next(item for item in result['items'] if item['source'] == 'orchestrator')
        self.assertEqual(worker['question_owner'], 'coordinator')
        self.assertEqual(decision['question_owner'], 'user')
        self.assertIn('不要重复索要已有授权', result['relay_instruction'])

    def test_triage_wait_still_surfaces_other_workers_questions(self):
        self.invoke('preferences', '--question-owner', 'coordinator', '--json')
        self.job('current')
        self.job('other', question='Find the test fixture path from the plan.')
        code, result = self.invoke('wait', 'current', '--timeout-seconds', '0.1', '--json')
        self.assertEqual(code, 3)
        self.assertEqual(result['coordinator_action'], 'resolve_or_relay')
        self.assertEqual(result['pending_inputs'][0]['job_id'], 'other')

    def test_expired_questions_are_diagnostic_and_never_reopened(self):
        path = self.job('old', question='Old question', state='expired')
        self.assertEqual(jobs.pending_inputs(), [])
        _, result = self.invoke('inbox', '--include-expired', '--json')
        self.assertEqual(result['items'][0]['state'], 'expired')
        self.assertFalse(result['items'][0]['accepts_reply'])
        self.assertEqual(jobs.read_questions(path)[0]['state'], 'expired')

    def test_human_answer_returns_only_to_the_matching_question(self):
        self.job('first', question='Candidate?')
        self.job('second', question='Seeds?')
        inbox = jobs.pending_inputs()
        item = next(item for item in inbox if item['job_id'] == 'second')
        human_answer = 'Use seeds 101, 202, 303, 404. Hold CUDA capture.'
        jobs.answer_worker_question(item['reply_route']['job_id'], item['reply_route']['question_id'], human_answer)
        self.assertEqual(jobs.read_questions(jobs.job_dir('second'))[0]['answer'], human_answer)
        self.assertEqual([item['job_id'] for item in jobs.pending_inputs()], ['first'])

    def test_plan_filter_does_not_mix_unrelated_questions(self):
        self.job('first', question='First plan?', plan='one-plan')
        self.job('second', question='Other plan?', plan='other-plan')
        _, result = self.invoke('inbox', '--plan-id', 'one-plan', '--json')
        self.assertEqual([item['job_id'] for item in result['items']], ['first'])

    def test_empty_inbox_can_wait_briefly_without_creating_a_question(self):
        code, result = self.invoke('inbox', '--wait-for-input', '--timeout-seconds', '0.05', '--json')
        self.assertEqual(code, 0)
        self.assertEqual(result['items'], [])
        self.assertFalse(jobs.jobs_dir().exists())


if __name__ == '__main__':
    unittest.main()
