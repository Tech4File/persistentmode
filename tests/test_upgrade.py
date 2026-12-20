"""The upgrade path has one job: bring the rules forward and never eat the user's work."""
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
INSTALL = REPO / "install"
UPGRADE = REPO / "scripts" / "upgrade.py"


def run(*args):
    return subprocess.run([sys.executable, str(UPGRADE), *args], capture_output=True, text=True)


def digest(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class UpgradeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.project = self.tmp / "proj"
        shutil.copytree(INSTALL / "project", self.project)
        for rel in (".roo/rules/persistent-mode.md", ".roo/rules-persistent-builder/auto-continue.md",
                    ".roo/rules-persistent-director/director.md"):
            dest = self.project / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(INSTALL / "zoo-code" / rel, dest)
        # what a user has after a few rounds
        (self.project / ".persistent-mode/STATE.md").write_text("iteration 7\nmy goals\n")
        (self.project / ".persistent-mode/PLAYBOOK").write_text("web-app\n")
        (self.project / ".persistent-mode/TASKS.md").write_text("my goal\n")
        manifest = json.loads((self.project / ".persistent-mode/INSTALLED.json").read_text())
        for rel in (".roo/rules/persistent-mode.md", ".persistent-mode/STATE.md", ".persistent-mode/PLAYBOOK"):
            path = self.project / rel
            if path.exists():
                manifest["files"][rel] = digest(path)
        (self.project / ".persistent-mode/INSTALLED.json").write_text(json.dumps(manifest))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_it_never_touches_memory(self):
        run(str(self.project), "--target", "zoo-code")
        self.assertEqual((self.project / ".persistent-mode/STATE.md").read_text(), "iteration 7\nmy goals\n")
        self.assertEqual((self.project / ".persistent-mode/PLAYBOOK").read_text(), "web-app\n")
        self.assertEqual((self.project / ".persistent-mode/TASKS.md").read_text(), "my goal\n")

    def test_a_file_the_user_edited_is_kept_and_written_beside_itself(self):
        rule = self.project / ".roo/rules/persistent-mode.md"
        rule.write_text(rule.read_text() + "\nMy own house rule: use tabs.\n")
        result = run(str(self.project), "--target", "zoo-code")
        self.assertIn("house rule", rule.read_text(), "the upgrade overwrote the user's edit")
        self.assertTrue((self.project / ".roo/rules/persistent-mode.md.new").exists())
        self.assertEqual(result.returncode, 1)

    def test_running_it_again_does_not_then_overwrite_the_edit(self):
        """Regression: the first version recorded the user's hash as ours, so run 2 deleted their edit."""
        rule = self.project / ".roo/rules/persistent-mode.md"
        rule.write_text(rule.read_text() + "\nMy own house rule: use tabs.\n")
        for _ in range(3):
            run(str(self.project), "--target", "zoo-code")
        self.assertIn("house rule", rule.read_text())
        manifest = json.loads((self.project / ".persistent-mode/INSTALLED.json").read_text())
        self.assertIn(".roo/rules/persistent-mode.md", manifest["conflicts"])
        self.assertNotIn(".roo/rules/persistent-mode.md", manifest["files"])

    def test_a_missing_file_is_restored(self):
        (self.project / ".roo/rules-persistent-builder/auto-continue.md").unlink()
        run(str(self.project), "--target", "zoo-code")
        self.assertTrue((self.project / ".roo/rules-persistent-builder/auto-continue.md").exists())

    def test_it_reports_the_version_it_is_on(self):
        out = run(str(self.project), "--dry-run").stdout
        version = (REPO / "VERSION").read_text().strip()
        self.assertIn(version, out)

    def test_dry_run_changes_nothing(self):
        rule = self.project / ".roo/rules-persistent-builder/auto-continue.md"
        rule.unlink()
        run(str(self.project), "--dry-run")
        self.assertFalse(rule.exists())


class SetupCheckTests(unittest.TestCase):
    """The answer to "what do I copy where?" must ship with the install, in every folder."""

    def test_the_setup_check_prompt_ships_everywhere(self):
        self.assertTrue((INSTALL / "home/prompts/setup-check.md").exists(),
                        "the payload is one copy per machine, so the prompt lives in install/home")

    def test_it_names_the_files_and_the_places(self):
        text = (INSTALL / "home/prompts/setup-check.md").read_text()
        for phrase in ("AGENTS.md", "TASKS.md", ".persistent-mode/GATES", ".persistent-mode/VERIFY_CMD",
                       "MISSING"):
            self.assertIn(phrase, text)

    def test_the_install_readme_covers_the_same_set(self):
        guide = (REPO / "install" / "README.md").read_text()
        for phrase in (".persistent-mode/TASKS.md", "GATES", "STATE.md", "PLAYBOOK", "install.py", "--tool"):
            self.assertIn(phrase, guide)


class VersionTests(unittest.TestCase):
    def test_version_is_stamped_where_a_user_can_see_it(self):
        version = (REPO / "VERSION").read_text().strip()
        self.assertIn(f"(v{version})", (REPO / "AGENTS.md").read_text().splitlines()[0])
        self.assertIn(version, (INSTALL / "zoo-code/import/persistent-builder.yaml").read_text().splitlines()[0])
        for folder in sorted(p for p in INSTALL.iterdir() if p.is_dir() and (p / ".persistent-mode/INSTALLED.json").exists()):
            with self.subTest(folder=folder.name):
                manifest = json.loads((folder / ".persistent-mode/INSTALLED.json").read_text())
                self.assertEqual(manifest["version"], version)


class IdleGateTests(unittest.TestCase):
    """The mode must not start a round because someone said hello."""

    def test_the_gate_reaches_the_mode_itself(self):
        text = (INSTALL / "zoo-code/import/persistent-builder.yaml").read_text()
        self.assertIn("Work requests only", text)
        self.assertIn("is this message work", text)

    # The file each tool actually loads as a rule. Playbooks and prompts are reference material the agent reads
    # on purpose, so they do not need the gate; these do.
    RULE_SURFACES = {
        "zoo-code": ["import/.roomodes.yaml", "import/persistent-builder.yaml", "import/persistent-director.yaml",
                     ".roo/rules/persistent-mode.md", ".roo/rules-persistent-builder/auto-continue.md",
                     ".roo/rules-persistent-director/director.md"],
        "cline": [".clinerules/persistent-mode.md",
                  ".clinerules/workflows/persistent-round.md", ".clinerules/workflows/persistent-director.md",
                  ".cline/skills/persistent-mode/SKILL.md"],
        "kilo": [".kilo/rules/persistent-mode.md",
                 ".kilo/agents/persistent-builder.md", ".kilo/agents/persistent-director.md"],
        "claude-code": ["CLAUDE.md", ".claude/skills/persistent-mode/SKILL.md"],
        "antigravity": [".agents/skills/persistent-mode/SKILL.md", ".agents/workflows/persistent-mode.md",
                        ".agents/workflows/persistent-director.md"],
        "cursor": [".cursor/rules/persistent-mode.mdc"],
        "copilot": [".github/copilot-instructions.md"],
        "gemini": ["GEMINI.md"],
        "devin": [".devin/rules/persistent-mode.md", ".windsurf/rules/persistent-mode.md"],
    }

    def test_every_rule_surface_has_the_gate(self):
        for folder, files in self.RULE_SURFACES.items():
            for rel in files:
                path = INSTALL / folder / rel
                with self.subTest(file=f"{folder}/{rel}"):
                    self.assertTrue(path.exists(), f"{path} is missing")
                    text = path.read_text()
                    self.assertTrue(
                        any(p in text for p in ("asks for work, or it does not", "greeting is fuel",
                                                "does not ask for work", "Work requests only")),
                        f"{rel} would act on a greeting")


class TaskTemplateTests(unittest.TestCase):
    """The end state is written before the work, so the template has to ask for it."""

    def test_the_task_template_asks_for_the_end_state_first(self):
        template = REPO / "templates" / "TASKS.md"
        text = template.read_text()
        self.assertIn("End state", text)
        self.assertIn("as if it already exists", text)
        self.assertIn("Gaps between here and that end state", text)
        self.assertLess(text.index("End state"), text.index("Gaps between"),
                        "the end state must come before the gaps")

    def test_the_installed_payload_carries_the_same_template(self):
        installed = REPO / "install" / "project" / ".persistent-mode" / "TASKS.md"
        self.assertEqual(installed.read_text(), (REPO / "templates" / "TASKS.md").read_text())


if __name__ == "__main__":
    unittest.main()
