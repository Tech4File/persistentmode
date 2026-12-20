"""The gate ladder and the think stage: the two things that make a long run go somewhere."""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
LOOP = REPO / "loop" / "run_loop.py"


class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.root = self.tmp / "proj"
        (self.root / ".persistent-mode" / "prompts").mkdir(parents=True)
        (self.root / "TASKS.md").write_text("goal\n")
        (self.root / ".persistent-mode/STATE.md").write_text("state\n")
        (self.root / ".persistent-mode/prompts/think.md").write_text("THINK-BODY-MARKER\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_loop(self, *extra, gates="true\nfalse\n", iterations=6):
        if gates is not None:
            (self.root / ".persistent-mode/GATES").write_text(gates)
        env = {**os.environ, "PERSISTENT_ROOT": str(self.root)}
        return subprocess.run(
            [sys.executable, str(LOOP), "--cmd", "cat", "--max-iterations", str(iterations),
             "--pause", "0", "--patience", "99", *extra],
            capture_output=True, text=True, timeout=120, cwd=str(self.root), env=env)

    def log_dir(self):
        return sorted((self.root / ".persistent-mode/logs").iterdir())[-1]

    def test_every_gate_runs_and_the_pass_count_is_recorded(self):
        out = self.run_loop(iterations=1).stdout
        self.assertIn("gate PASS: true", out)
        self.assertIn("gate FAIL: false", out)
        self.assertIn("1/2 pass", out)
        verify = (self.root / ".persistent-mode/VERIFY.log").read_text()
        self.assertIn("[PASS] true", verify)
        self.assertIn("[FAIL] false", verify)
        progress = json.loads((self.root / ".persistent-mode/PROGRESS.json").read_text())
        self.assertEqual(progress["rounds"][0]["passed"], 1)
        self.assertEqual(progress["rounds"][0]["failed"], ["false"])

    def test_all_gates_passing_is_what_done_means(self):
        out = self.run_loop(iterations=2, gates="true\ntrue\n").stdout
        self.assertIn("2/2 pass", out)

    def test_a_flat_ladder_gets_a_think_round_instead_of_another_guess(self):
        """The whole point: no gate moved for N rounds, so the next prompt asks for a hypothesis first."""
        self.run_loop()
        rounds = sorted((self.root / ".persistent-mode/logs").iterdir())[-1].glob("iter-*.txt")
        texts = [p.read_text() for p in sorted(rounds)]
        self.assertFalse(any("THINK FIRST" in t for t in texts[:3]), "thought too early")
        self.assertTrue(any("THINK FIRST" in t for t in texts), "no think round was ever injected")
        thinker = next(t for t in texts if "THINK FIRST" in t)
        self.assertIn("THINK-BODY-MARKER", thinker)
        self.assertIn("Still failing: false", thinker)

    def test_a_think_round_that_changes_nothing_ends_the_run_honestly(self):
        self.run_loop()
        status = (self.root / ".persistent-mode/STATUS").read_text()
        self.assertIn("BLOCKED", status)
        self.assertIn("no gate improved after a think round", status)

    def test_no_think_flag_disables_it(self):
        out = self.run_loop("--no-think").stdout
        self.assertNotIn("THINK FIRST", out)

    def test_the_think_stage_is_off_the_clock_when_no_gates_exist(self):
        out = self.run_loop(gates=None, iterations=2).stdout
        self.assertIn("no --verify and no .persistent-mode/GATES", out)


class ProgressTests(unittest.TestCase):
    """The stagnation counter: counting backwards from the end reports 0 forever, which hides a stuck loop."""

    def test_a_flat_line_counts_as_stagnation(self):
        sys.path.insert(0, str(LOOP.parent))
        os.environ["PERSISTENT_ROOT"] = tempfile.mkdtemp()
        try:
            import run_loop
            rows = [{"iteration": i, "passed": 1, "total": 2, "failed": ["b"]} for i in (1, 2, 3)]
            path = pathlib.Path(run_loop.state_dir()) / "PROGRESS.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"rounds": rows[:2]}))
            progress = run_loop.record_progress(3, [{"cmd": "a", "code": 0}, {"cmd": "b", "code": 1}], 1)
            self.assertEqual(progress["since_improvement"], 2)
            path.write_text(json.dumps({"rounds": rows[:1]}))
            progress = run_loop.record_progress(2, [{"cmd": "a", "code": 0}, {"cmd": "b", "code": 0}], 2)
            self.assertEqual(progress["since_improvement"], 0, "an improvement must reset the counter")
        finally:
            del os.environ["PERSISTENT_ROOT"]


if __name__ == "__main__":
    unittest.main()
