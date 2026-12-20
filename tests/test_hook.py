"""Tests for the Claude Code Stop hook. Runs it in a temp project directory."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HOOK = pathlib.Path(__file__).resolve().parent.parent / "integrations/claude-code/persistent_stop_hook.py"


class HookTests(unittest.TestCase):
    def setUp(self):
        self.proj = pathlib.Path(tempfile.mkdtemp())
        (self.proj / ".persistent-mode").mkdir()
        (self.proj / ".persistent-mode" / "STATE.md").write_text("# state\n")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("PERSISTENT_")}
        self.env["CLAUDE_PROJECT_DIR"] = str(self.proj)

    def tearDown(self):
        shutil.rmtree(self.proj, ignore_errors=True)

    def run_hook(self, **extra):
        env = {**self.env, **extra}
        res = subprocess.run([sys.executable, str(HOOK)], input="{}", capture_output=True, text=True,
                             env=env, timeout=60)
        return res.returncode, res.stdout.strip()

    def test_inactive_by_default_never_blocks(self):
        code, out = self.run_hook()
        self.assertEqual((code, out), (0, ""))

    def test_active_without_status_blocks(self):
        (self.proj / ".persistent-mode" / "ACTIVE").touch()
        code, out = self.run_hook()
        self.assertEqual(json.loads(out)["decision"], "block")

    def test_status_done_allows(self):
        (self.proj / ".persistent-mode" / "ACTIVE").touch()
        (self.proj / ".persistent-mode" / "STATUS").write_text("DONE\n")
        self.assertEqual(self.run_hook(), (0, ""))

    def test_loop_env_disables_hook(self):
        (self.proj / ".persistent-mode" / "ACTIVE").touch()
        self.assertEqual(self.run_hook(PERSISTENT_LOOP="1"), (0, ""))

    def test_verify_failure_is_sent_back(self):
        (self.proj / ".persistent-mode" / "ACTIVE").touch()
        out = json.loads(self.run_hook(PERSISTENT_VERIFY="echo BROKEN; exit 1")[1])
        self.assertIn("BROKEN", out["reason"])

    def test_block_cap_allows_stop(self):
        (self.proj / ".persistent-mode" / "ACTIVE").touch()
        self.assertEqual(json.loads(self.run_hook(PERSISTENT_MAX_BLOCKS="1")[1])["decision"], "block")
        self.assertEqual(self.run_hook(PERSISTENT_MAX_BLOCKS="1"), (0, ""))


if __name__ == "__main__":
    unittest.main()
