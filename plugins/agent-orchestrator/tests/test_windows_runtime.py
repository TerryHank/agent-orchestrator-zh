from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import cli_agent_job as runner


@unittest.skipUnless(os.name == "nt", "Windows runtime regression tests")
class WindowsRuntimeTests(unittest.TestCase):
    def spawn(self, *args):
        return subprocess.Popen([sys.executable, *args], creationflags=subprocess.CREATE_NO_WINDOW)

    def test_pid_probe_does_not_terminate_process(self):
        process = self.spawn("-c", "import time; time.sleep(20)")
        try:
            self.assertTrue(runner.pid_alive(process.pid))
            self.assertTrue(runner.pid_alive(process.pid))
            self.assertIsNone(process.poll())
        finally:
            process.terminate()
            process.wait(timeout=5)
        self.assertFalse(runner.pid_alive(process.pid))

    def test_lock_serializes_processes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            code = "\n".join([
                "import sys,time", "from pathlib import Path",
                f"sys.path.insert(0, {str(SCRIPTS)!r})",
                "from cli_agent_job import record_lock", "root=Path(sys.argv[1])",
                "with record_lock(root/'state.json'):",
                "    with (root/'events').open('a') as f: f.write(sys.argv[2]+' start\\n')",
                "    time.sleep(0.4)",
                "    with (root/'events').open('a') as f: f.write(sys.argv[2]+' end\\n')",
            ])
            processes = [self.spawn("-c", code, str(root), name) for name in ("a", "b")]
            try:
                for process in processes:
                    self.assertEqual(process.wait(timeout=10), 0)
                events = (root / 'events').read_text().splitlines()
                self.assertIn(events, [
                    ['a start', 'a end', 'b start', 'b end'],
                    ['b start', 'b end', 'a start', 'a end'],
                ])
            finally:
                for process in processes:
                    if process.poll() is None:
                        process.terminate()
                        process.wait(timeout=5)

    def test_termination_stops_owned_child_tree(self):
        with tempfile.TemporaryDirectory() as temp:
            pid_file = Path(temp) / 'child.pid'
            code = "import subprocess,sys,time; from pathlib import Path; p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)']); Path(sys.argv[1]).write_text(str(p.pid)); time.sleep(60)"
            parent = self.spawn('-c', code, str(pid_file))
            child_pid = None
            try:
                deadline = time.monotonic() + 5
                while not pid_file.exists() and time.monotonic() < deadline:
                    time.sleep(0.05)
                child_pid = int(pid_file.read_text())
                self.assertTrue(runner.pid_alive(child_pid))
                runner.terminate_process_group(parent.pid, force=True)
                parent.wait(timeout=5)
                self.assertFalse(runner.pid_alive(child_pid))
            finally:
                if parent.poll() is None:
                    runner.terminate_process_group(parent.pid, force=True)
                    parent.wait(timeout=5)
                if child_pid and runner.pid_alive(child_pid):
                    runner.terminate_process_group(child_pid, force=True)


if __name__ == '__main__':
    unittest.main()
