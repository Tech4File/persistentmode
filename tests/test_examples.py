"""The trial projects must be real: they fail their own verify command until the agent does the work."""
import pathlib
import re
import subprocess
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
EXAMPLES = REPO / "examples"


class ExampleTests(unittest.TestCase):
    def examples(self):
        for d in sorted(EXAMPLES.iterdir()):
            if d.is_dir():
                yield d

    def test_every_example_is_set_up_for_a_run(self):
        names = {d.name for d in self.examples()}
        self.assertEqual(names, {"todo-app", "shop-web", "game-3d"})
        for d in self.examples():
            with self.subTest(example=d.name):
                for needed in (".persistent-mode/TASKS.md", "README.md", ".persistent-mode/STATE.md",
                           ".persistent-mode/GATES"):
                    self.assertTrue((d / needed).exists(), f"{d.name} missing {needed}")

    def test_tasks_have_unmet_criteria(self):
        for d in self.examples():
            with self.subTest(example=d.name):
                tasks = (d / ".persistent-mode/TASKS.md").read_text()
                unchecked = len(re.findall(r"^- \[ \]", tasks, re.M))
                self.assertGreaterEqual(unchecked, 5, f"{d.name} needs real criteria")

    def test_verify_command_fails_at_the_start(self):
        """If it already passes, there is nothing for the agent to do and the test is worthless."""
        for d in self.examples():
            with self.subTest(example=d.name):
                cmd = (d / ".persistent-mode" / "GATES").read_text().splitlines()[0].strip()
                self.assertTrue(cmd, f"{d.name} has no verify command")
                res = subprocess.run(cmd, shell=True, cwd=d, capture_output=True, text=True, timeout=180)
                self.assertNotEqual(res.returncode, 0,
                                    f"{d.name}: verify passes already, so the trial proves nothing\n{res.stdout[-800:]}")

    def test_no_skipped_or_disabled_tests(self):
        for d in self.examples():
            for f in list(d.rglob("*.py")) + list(d.rglob("*.mjs")):
                text = f.read_text()
                with self.subTest(file=f.name):
                    self.assertNotIn("pytest.mark.skip", text)
                    self.assertNotIn("test.skip", text.replace("test.skipIf", ""))


class PlaybookTests(unittest.TestCase):
    def test_every_playbook_has_a_ladder_and_a_verify_section(self):
        books = sorted((REPO / "playbooks").glob("*.md"))
        self.assertGreaterEqual(len(books), 5)  # 4 playbooks + README
        for b in books:
            if b.name == "README.md":
                continue
            text = b.read_text()
            with self.subTest(playbook=b.name):
                self.assertIn("Stage ladder", text)
                self.assertIn("Verify", text)


class DirectorPromptTests(unittest.TestCase):
    def test_director_reads_the_log_not_a_paste(self):
        text = (REPO / "prompts" / "director.md").read_text()
        self.assertIn(".persistent-mode/VERIFY.log", text)
        self.assertIn("ANALYSIS", text)
        self.assertIn("PLAYBOOK", text)
        self.assertNotIn("the user will paste", text)

    def test_builder_writes_the_log(self):
        for f in ("AGENTS.md", "prompts/continue.md", "prompts/director.md"):
            with self.subTest(file=f):
                self.assertIn("VERIFY.log", (REPO / f).read_text())


if __name__ == "__main__":
    unittest.main()
