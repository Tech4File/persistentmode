"""Tests for loop/run_loop.py using stand-in commands (no model calls)."""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent


class LoopTests(unittest.TestCase):
    def setUp(self):
        # Run against a copy so tests never touch the real state, using the installed (hidden) layout.
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        for rel in ["loop", "prompts", "playbooks"]:
            shutil.copytree(REPO / rel, self.tmp / rel)
        shutil.copy(REPO / "AGENTS.md", self.tmp / "AGENTS.md")
        state = self.tmp / ".persistent-mode"
        state.mkdir()
        shutil.copy(REPO / "templates" / "STATE.md", state / "STATE.md")
        shutil.copy(REPO / "templates" / "TASKS.md", state / "TASKS.md")
        (self.tmp / ".gitignore").write_text(".persistent-mode/\n")
        subprocess.run(["git", "init", "-q"], cwd=self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_loop(self, *args):
        res = subprocess.run([sys.executable, "loop/run_loop.py", *args], cwd=self.tmp,
                             capture_output=True, text=True, timeout=120)
        return res.stdout + res.stderr

    def test_state_and_logs_stay_out_of_git(self):
        self.run_loop("--cmd", "cat >/dev/null; echo working", "--verify", "false",
                      "--max-iterations", "1", "--pause", "0")
        state = self.tmp / ".persistent-mode"
        self.assertTrue((state / "VERIFY.log").exists(), "VERIFY.log must be written")
        self.assertTrue(any((state / "logs").glob("run-*/iter-001.txt")), "logs must be written")
        status = subprocess.run(["git", "status", "--porcelain"], cwd=self.tmp, capture_output=True, text=True)
        self.assertNotIn(".persistent-mode", status.stdout)
        self.assertNotIn("VERIFY.log", status.stdout)

    def test_stop_file_inside_hidden_folder_stops_the_run(self):
        (self.tmp / ".persistent-mode" / "STOP").touch()
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--max-iterations", "3", "--pause", "0")
        self.assertIn("STOP file found", out)

    def script(self, name, body):
        """Write a stand-in agent into the temp project."""
        f = self.tmp / name
        f.write_text("#!/bin/sh\ncat >/dev/null\n" + body + "\n")
        f.chmod(0o755)
        return f"./{name}"

    def test_rate_limit_is_waited_out_then_the_round_continues(self):
        cmd = self.script("agent.sh", 'if [ -f .persistent-mode/tried ]; then echo "did the work"; '
                                      'else touch .persistent-mode/tried; '
                                      'echo "Error code: 429 - rate_limit_error"; exit 1; fi')
        out = self.run_loop("--cmd", cmd, "--verify", "true", "--retry-wait", "0",
                            "--max-iterations", "1", "--pause", "0")
        self.assertIn("RATE LIMIT hit", out)
        self.assertIn("retrying the same round", out)
        self.assertIn("worker exit=0", out)

    def test_rate_limit_that_never_clears_stops_after_max_retries(self):
        cmd = self.script("always429.sh", 'echo "429 Too Many Requests"; exit 1')
        out = self.run_loop("--cmd", cmd, "--retry-wait", "0", "--max-retries", "2",
                            "--max-iterations", "2", "--pause", "0")
        self.assertIn("RATE LIMIT hit", out)
        self.assertIn("still failing after 2 retries", out)

    def test_bad_api_key_stops_immediately(self):
        cmd = self.script("badauth.sh", 'echo "401 Unauthorized: invalid_api_key"; exit 1')
        out = self.run_loop("--cmd", cmd, "--retry-wait", "0", "--max-iterations", "3", "--pause", "0")
        self.assertIn("not fixed by waiting", out)
        self.assertNotIn("RATE LIMIT", out)
        self.assertIn("BLOCKED", (self.tmp / ".persistent-mode" / "STATUS").read_text())

    def test_context_overflow_tells_the_user_to_start_a_new_chat(self):
        cmd = self.script("toobig.sh", 'echo "maximum context length is 128000 tokens"; exit 1')
        out = self.run_loop("--cmd", cmd, "--retry-wait", "0", "--max-iterations", "2", "--pause", "0")
        self.assertIn("new chat", out)

    def test_no_retry_flag_fails_fast(self):
        cmd = self.script("always429.sh", 'echo "429 Too Many Requests"; exit 1')
        out = self.run_loop("--cmd", cmd, "--retry-wait", "0", "--no-retry", "--max-iterations", "3",
                            "--pause", "0")
        self.assertNotIn("RATE LIMIT hit", out)
        self.assertIn("Two consecutive failures", out)

    def test_stop_file_interrupts_a_wait(self):
        cmd = self.script("always429.sh", 'echo "429 Too Many Requests"; exit 1')
        (self.tmp / ".persistent-mode" / "STOP").touch()
        out = self.run_loop("--cmd", cmd, "--retry-wait", "30", "--max-iterations", "2", "--pause", "0")
        self.assertIn("STOP file found", out)

    def test_verify_hiccup_is_retried_once(self):
        v = self.tmp / "verify.sh"
        v.write_text("#!/bin/sh\nif [ -f .persistent-mode/vtried ]; then echo ok; exit 0; fi\n"
                     "touch .persistent-mode/vtried; echo '503 Service Unavailable'; exit 1\n")
        v.chmod(0o755)
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--verify", "./verify.sh",
                            "--retry-wait", "0", "--max-iterations", "1", "--pause", "0")
        self.assertIn("looks like a network/provider hiccup", out)
        self.assertIn("verify exit=0", out)

    def test_paused_marker_exists_only_while_waiting(self):
        cmd = self.script("always429.sh", 'echo "429 Too Many Requests"; exit 1')
        self.run_loop("--cmd", cmd, "--retry-wait", "0", "--max-retries", "1", "--max-iterations", "1",
                      "--pause", "0")
        self.assertFalse((self.tmp / ".persistent-mode" / "PAUSED").exists())

    def test_checkpoint_saves_changed_files_before_a_round(self):
        (self.tmp / "notes.txt").write_text("hand edited\n")
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--max-iterations", "1", "--pause", "0")
        self.assertIn("checkpoint:", out)
        self.assertIn("changed file(s) saved", out)
        saved = self.tmp / ".persistent-mode" / "checkpoints" / "round-001" / "notes.txt"
        self.assertEqual(saved.read_text(), "hand edited\n")

    def test_restore_undoes_a_wrecked_round(self):
        (self.tmp / "notes.txt").write_text("good version\n")
        self.run_loop("--cmd", "cat >/dev/null; echo working", "--max-iterations", "1", "--pause", "0")
        (self.tmp / "notes.txt").write_text("WRECKED\n")
        out = self.run_loop("--restore-round", "1")
        self.assertIn("restored: notes.txt", out)
        self.assertEqual((self.tmp / "notes.txt").read_text(), "good version\n")

    def test_restore_recreates_a_deleted_tracked_file(self):
        (self.tmp / "keep.txt").write_text("tracked\n")
        subprocess.run(["git", "add", "-A"], cwd=self.tmp)
        subprocess.run(["git", "-c", "user.email=a@b", "-c", "user.name=t", "commit", "-qm", "base"],
                       cwd=self.tmp)
        self.run_loop("--cmd", "cat >/dev/null; echo working", "--max-iterations", "1", "--pause", "0")
        (self.tmp / "keep.txt").unlink()
        self.run_loop("--restore-round", "1")
        self.assertEqual((self.tmp / "keep.txt").read_text(), "tracked\n")

    def test_no_checkpoint_flag_skips_it(self):
        (self.tmp / "notes.txt").write_text("x\n")
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--no-checkpoint",
                            "--max-iterations", "1", "--pause", "0")
        self.assertNotIn("checkpoint:", out)
        self.assertFalse((self.tmp / ".persistent-mode" / "checkpoints").exists())

    def test_a_second_run_refuses_to_share_the_state_folder(self):
        import os
        (self.tmp / ".persistent-mode" / "LOCK").write_text(f"{os.getpid()} test-harness\n")  # alive
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--max-iterations", "1", "--pause", "0")
        self.assertIn("Another run is already active", out)

    def test_a_stale_lock_is_cleared(self):
        (self.tmp / ".persistent-mode" / "LOCK").write_text("999999 old\n")  # no such process
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--max-iterations", "1", "--pause", "0")
        self.assertIn("clearing a stale lock", out)
        self.assertIn("worker running", out)

    def test_lock_is_released_when_the_run_ends(self):
        self.run_loop("--cmd", "cat >/dev/null; echo working", "--max-iterations", "1", "--pause", "0")
        self.assertFalse((self.tmp / ".persistent-mode" / "LOCK").exists())

    def test_audit_runs_after_done_and_reports_gaps(self):
        d = ("cat >/dev/null; printf 'AUDIT: GAPS\\nFINDINGS:\\n- discount rounding untested - no test "
             "asserts the rounding step\\nFIX_PROMPT:\\nadd a rounding test\\n'")
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--director-cmd", d, "--audit",
                            "--max-iterations", "1", "--pause", "0")
        self.assertIn("audit verdict: GAPS", out)
        self.assertIn("discount rounding untested", out)
        self.assertTrue((self.tmp / ".persistent-mode" / "AUDIT.md").exists())

    def test_audit_round_fixes_then_rechecks(self):
        counter = self.tmp / "audits"
        d = (f"cat >/dev/null; n=$(cat {counter} 2>/dev/null || echo 0); n=$((n+1)); echo $n > {counter}; "
             "if [ $n -eq 1 ]; then printf 'AUDIT: GAPS\\nFINDINGS:\\n- missing state\\nFIX_PROMPT:\\nadd it\\n'; "
             "else printf 'AUDIT: SOUND\\nFINDINGS:\\n- all criteria evidenced\\nFIX_PROMPT:\\n'; fi")
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--director-cmd", d, "--audit",
                            "--audit-rounds", "1", "--verify", "true", "--max-iterations", "1", "--pause", "0")
        self.assertIn("fixing the top finding", out)
        self.assertIn("audit verdict after the fix: SOUND", out)

    def test_works_without_git(self):
        """Sandboxes and zip uploads have no git. The stall detector must still see changes."""
        shutil.rmtree(self.tmp / ".git", ignore_errors=True)
        counter = self.tmp / "rounds"
        cmd = self.script("changing.sh", f"n=$(cat {counter} 2>/dev/null || echo 0); n=$((n+1)); echo $n > {counter}; echo \"worked, now the total is $n\"")
        out = self.run_loop("--cmd", cmd, "--max-iterations", "2", "--pause", "0")
        self.assertIn("iteration 2/2", out)
        self.assertNotIn("stalled", out)

    def test_export_and_import_state(self):
        (self.tmp / ".persistent-mode" / "STATE.md").write_text("# State\n\nNext step: ship it\n")
        (self.tmp / ".persistent-mode" / "VERIFY_CMD").write_text("make test\n")
        out = self.run_loop("--export-state", "memory.md")
        self.assertIn("Exported the memory", out)
        exported = (self.tmp / "memory.md").read_text()
        self.assertIn("ship it", exported)
        (self.tmp / ".persistent-mode" / "STATE.md").write_text("# State\n\nlost\n")
        out = self.run_loop("--import-state", "memory.md")
        self.assertIn("restored: STATE.md", out)
        self.assertIn("ship it", (self.tmp / ".persistent-mode" / "STATE.md").read_text())

    def test_dry_run_calls_nothing(self):
        out = self.run_loop("--cmd", "exit 1", "--dry-run")
        self.assertIn("No agent was called", out)

    def test_done_marker_stops_when_no_verify(self):
        out = self.run_loop("--cmd", "cat >/dev/null; echo PERSISTENT_MODE: DONE",
                            "--max-iterations", "5", "--pause", "0")
        self.assertIn("Worker reports DONE", out)
        self.assertNotIn("iteration 2/", out)

    def test_done_marker_ignored_when_verify_fails(self):
        out = self.run_loop("--cmd", "cat >/dev/null; echo PERSISTENT_MODE: DONE",
                            "--verify", "false", "--max-iterations", "2", "--pause", "0")
        self.assertIn("worker said DONE but verify is failing", out)

    def test_repeated_done_claims_with_failing_verify_end_the_run(self):
        """The exact failure the user worries about: the agent keeps saying finished."""
        out = self.run_loop("--cmd", "cat >/dev/null; echo PERSISTENT_MODE: DONE",
                            "--verify", "false", "--max-iterations", "6", "--pause", "0")
        self.assertIn("called this finished 2 times", out)
        self.assertNotIn("iteration 3/", out)

    def test_identical_answers_twice_end_the_run(self):
        out = self.run_loop("--cmd", "cat >/dev/null; echo looking at the code, nothing obvious",
                            "--verify", "false", "--max-iterations", "6", "--pause", "0")
        self.assertIn("repeating itself", out)
        self.assertNotIn("iteration 4/", out)

    def test_director_repeating_its_prompt_ends_the_run(self):
        d = "cat >/dev/null; printf 'VERDICT: CONTINUE\\nNEXT_PROMPT:\\nfix the parser\\n'"
        out = self.run_loop("--cmd", "cat >/dev/null; echo did something", "--director", "--director-cmd", d,
                            "--verify", "false", "--max-iterations", "6", "--pause", "0")
        self.assertIn("same next prompt twice", out)

    def test_director_contradicting_verify_twice_ends_the_run(self):
        d = "cat >/dev/null; printf 'VERDICT: DONE\\nNEXT_PROMPT:\\ndone\\n'"
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--director", "--director-cmd", d,
                            "--verify", "false", "--max-iterations", "6", "--pause", "0")
        self.assertIn("keeps calling it done while the check fails", out)
        self.assertNotIn("iteration 4/", out)

    def test_director_no_progress_stops(self):
        d = "cat >/dev/null; printf 'VERDICT: NO_PROGRESS\\nNEXT_PROMPT:\\n\\n'"
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--director", "--director-cmd", d,
                            "--max-iterations", "4", "--pause", "0")
        self.assertIn("NO_PROGRESS", out)

    def test_patience_flag_raises_the_tolerance(self):
        out = self.run_loop("--cmd", "cat >/dev/null; echo PERSISTENT_MODE: DONE",
                            "--verify", "false", "--patience", "3", "--max-iterations", "6", "--pause", "0")
        self.assertIn("(3/3)", out)

    def test_two_failures_stop(self):
        out = self.run_loop("--cmd", "exit 3", "--max-iterations", "5", "--pause", "0")
        self.assertIn("Two consecutive failures", out)

    def test_director_done_with_verify_passing_stops(self):
        d = "cat >/dev/null; printf 'VERDICT: DONE\\nNEXT_PROMPT:\\nx\\n'"
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--director", "--director-cmd", d,
                            "--verify", "true", "--max-iterations", "4", "--pause", "0")
        self.assertIn("Director reports DONE and verify passes", out)

    def test_refine_round_runs_once_then_stops(self):
        counter = self.tmp / "count"
        d = (f"n=$(cat {counter} 2>/dev/null || echo 0); n=$((n+1)); echo $n > {counter}; "
             "if [ $n -eq 2 ]; then printf 'VERDICT: CONTINUE\\nNEXT_PROMPT:\\nrefine\\n'; "
             "else printf 'VERDICT: DONE\\nNEXT_PROMPT:\\nx\\n'; fi")
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--director", "--director-cmd", d,
                            "--verify", "true", "--refine-rounds", "1", "--max-iterations", "6", "--pause", "0")
        self.assertIn("Refine round", out)
        self.assertEqual(out.count("worker running"), 2)

    def test_preset_resolves_commands(self):
        out = self.run_loop("--preset", "cline", "--dry-run")
        self.assertIn("Dry run OK", out)

    def test_needs_cmd_or_preset(self):
        out = self.run_loop("--dry-run")
        self.assertIn("give --cmd or --preset", out)

    def test_director_file_edit_is_warned(self):
        d = "echo changed > director_edit.txt; printf 'VERDICT: DONE\\nNEXT_PROMPT:\\nx\\n'"
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--director", "--director-cmd", d,
                            "--verify", "true", "--max-iterations", "2", "--pause", "0")
        self.assertIn("the Director changed files", out)

    def test_unparsable_director_falls_back(self):
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--director",
                            "--director-cmd", "echo garbage", "--max-iterations", "3", "--pause", "0")
        self.assertIn("falling back to template prompt", out)

    def test_blocked_director_stops(self):
        d = "cat >/dev/null; printf 'VERDICT: BLOCKED\\nNEXT_PROMPT:\\nneed key\\n'"
        out = self.run_loop("--cmd", "cat >/dev/null; echo working", "--director", "--director-cmd", d,
                            "--max-iterations", "3", "--pause", "0")
        self.assertIn("Director reports BLOCKED", out)


if __name__ == "__main__":
    unittest.main()
