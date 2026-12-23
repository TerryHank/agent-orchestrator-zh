from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins/agent-orchestrator"
spec = importlib.util.spec_from_file_location("install_zh", ROOT / "tools/install_zh.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class LocalizationTests(unittest.TestCase):
    def test_html_is_chinese_with_stable_controls(self):
        html = (PLUGIN / "web/index.html").read_text(encoding="utf-8")
        for text in ('lang="zh-CN"', '中文版', '>项目<', '>智能体<', '>消息<',
                     '>文件<', '>测试<', '>用量<', '>暂停刷新<', 'aria-label="项目导航"'):
            self.assertIn(text, html)
        for text in ('Skip to project', 'Connecting locally', 'Select an agent', 'Pause refresh'):
            self.assertNotIn(text, html)

    def test_dynamic_messages_and_statuses_are_chinese(self):
        script = (PLUGIN / "web/app.js").read_text(encoding="utf-8")
        for text in ('每 2 秒刷新一次', '恢复刷新', '发送回答', '回答已保存',
                     '等待审核', '输入 Token', '输出 Token', "toLocaleDateString('zh-CN'",
                     '"not_ready": "尚未进入审核"', '"repair_required": "需修复"',
                     '后续已解决'):
            self.assertIn(text, script)
        for text in ('Needs answer', 'Awaiting review', 'No agents match this filter.',
                     'Answer saved. The agent can continue.', 'Connection unavailable'):
            self.assertNotIn(text, script)

    def test_config_change_preserves_other_settings(self):
        source = installer.SOURCES["github"]
        before = '# keep\nmodel = "test"\n[marketplaces.agent-orchestrator]\nsource_type = "git"\nsource = "https://example.invalid/old.git"\n\n[projects.demo]\ntrust_level = "trusted"\n'.replace('\n', '\r\n')
        updated = installer.configure(before, source)
        first, second = tomllib.loads(before), tomllib.loads(updated)
        first["marketplaces"]["agent-orchestrator"]["source"] = source
        self.assertEqual(first, second)
        self.assertEqual(installer.configure(updated, source), updated)
        self.assertIn('# keep\r\nmodel = "test"', updated)

    def test_git_checkout_line_endings_are_preserved_when_content_matches(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            (home / 'config.toml').write_text(installer.configure('', installer.SOURCES['github']), encoding='utf-8')
            target = home / '.tmp/marketplaces/agent-orchestrator/plugins/agent-orchestrator'
            for name in installer.FILES:
                path = target / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((PLUGIN / name).read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
            self.assertTrue(installer.apply(home, installer.SOURCES['github'], check=True)['ok'])
            self.assertEqual(installer.apply(home, installer.SOURCES['github'])['changed_files'], 0)
            self.assertIn(b'\r\n', (target / 'web/index.html').read_bytes())

    def test_apply_is_idempotent_preserves_runtime_and_backs_up(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            target = home / 'plugins/cache/agent-orchestrator/agent-orchestrator/0.7.1'
            (target / 'web').mkdir(parents=True)
            (target / 'scripts').mkdir()
            (target / 'web/index.html').write_text('<html lang="en">')
            runtime = target / 'scripts/cli_agent_job.py'
            runtime.write_bytes(b'running runtime: do not replace')
            state = home / 'agent-orchestrator/jobs/active/meta.json'
            state.parent.mkdir(parents=True)
            state.write_bytes(b'active job must survive')
            result = installer.apply(home, installer.SOURCES['github'])
            self.assertTrue(result['ok'])
            self.assertEqual(result['restarted_processes'], 0)
            self.assertEqual(runtime.read_bytes(), b'running runtime: do not replace')
            self.assertEqual(state.read_bytes(), b'active job must survive')
            backup = Path(result['backup']) / target.relative_to(home) / 'web/index.html'
            self.assertEqual(backup.read_text(), '<html lang="en">')
            self.assertTrue(installer.apply(home, installer.SOURCES['github'], check=True)['ok'])
            self.assertEqual(installer.apply(home, installer.SOURCES['github'])['changed_files'], 0)
            upgraded = installer.apply(home, installer.SOURCES['github'], update_runtime=True)
            self.assertEqual(runtime.read_bytes(), (PLUGIN / 'scripts/cli_agent_job.py').read_bytes())
            self.assertEqual(state.read_bytes(), b'active job must survive')
            saved_runtime = Path(upgraded['backup']) / target.relative_to(home) / 'scripts/cli_agent_job.py'
            self.assertEqual(saved_runtime.read_bytes(), b'running runtime: do not replace')
            self.assertTrue(installer.apply(home, installer.SOURCES['github'], check=True, update_runtime=True)['ok'])


if __name__ == '__main__':
    unittest.main()
