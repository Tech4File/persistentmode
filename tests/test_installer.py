"""install.py: one entry point, and it proves itself on whatever machine runs it."""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

REPO = pathlib.Path(__file__).resolve().parent.parent
INSTALL = REPO / "scripts" / "install.py"


def run(*args, cwd=None):
    return subprocess.run([sys.executable, str(INSTALL), *args], capture_output=True, text=True, cwd=cwd,
                          timeout=300)


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.project = self.tmp / "proj"
        self.project.mkdir()
        subprocess.run(["git", "init", "-q", str(self.project)], check=False)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_the_self_test_passes(self):
        """This is the promise: nobody has to hand-hold the install."""
        res = run("--self-test")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("checks passed", res.stdout)
        self.assertNotIn("FAIL", res.stdout)

    def test_install_puts_one_hidden_folder_plus_zoo_mode_file_in_the_project(self):
        res = run("--project", str(self.project), "--tool", "zoo-code")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        names = sorted(p.name for p in self.project.iterdir())
        self.assertEqual(names, [".git", ".gitignore", ".persistent-mode", ".roo", ".roomodes"])

    def test_zoo_modes_are_selectable_without_an_import_dialog(self):
        """The mode has to be in Zoo's mode list after install, or the user is left guessing."""
        res = run("--project", str(self.project), "--tool", "zoo-code")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        modes = json.loads((self.project / ".roomodes").read_text())["customModes"]
        slugs = [m["slug"] for m in modes]
        self.assertEqual(slugs, ["persistent-builder", "persistent-builder-lite", "persistent-booster", "persistent-director"])
        for mode in modes:
            self.assertTrue(mode["roleDefinition"].strip())
            self.assertTrue(mode["groups"])
        self.assertIn("selectable in Zoo", res.stdout)

    def test_an_empty_roomodes_gets_the_modes_and_no_new_file(self):
        (self.project / ".roomodes").write_text("")
        res = run("--project", str(self.project), "--tool", "zoo-code")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        slugs = [m["slug"] for m in json.loads((self.project / ".roomodes").read_text())["customModes"]]
        self.assertEqual(slugs, ["persistent-builder", "persistent-builder-lite", "persistent-booster", "persistent-director"])
        self.assertFalse((self.project / ".roomodes.new").exists(), "an empty file is not a conflict")

    def test_a_yaml_roomodes_is_backed_up_not_stranded(self):
        """The old behaviour left a .roomodes nobody could use; the modes have to be selectable."""
        yaml_text = "customModes:\n  - slug: my-old-mode\n    name: Old\n    roleDefinition: x\n"
        (self.project / ".roomodes").write_text(yaml_text)
        res = run("--project", str(self.project), "--tool", "zoo-code")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("selectable in Zoo", res.stdout)
        slugs = [m["slug"] for m in json.loads((self.project / ".roomodes").read_text())["customModes"]]
        self.assertEqual(slugs, ["persistent-builder", "persistent-builder-lite", "persistent-booster", "persistent-director"])
        backups = list(self.project.glob(".roomodes.bak-*"))
        self.assertEqual(len(backups), 1, "the user's file must be kept")
        self.assertEqual(backups[0].read_text(), yaml_text, "byte for byte")

    def test_keep_roomodes_is_the_opt_out(self):
        (self.project / ".roomodes").write_text("customModes: []\n")
        res = run("--project", str(self.project), "--tool", "zoo-code", "--keep-roomodes")
        self.assertIn("not installed", res.stdout)
        self.assertEqual((self.project / ".roomodes").read_text(), "customModes: []\n")

    def test_a_normal_install_touches_no_other_mode_in_the_project(self):
        """Zoo feeds .roo/rules/ to every mode. Ours must not be in it."""
        run("--project", str(self.project), "--tool", "zoo-code")
        self.assertFalse((self.project / ".roo/rules/persistent-mode.md").exists(),
                         "a workspace-wide rule file would apply to Zoo's own modes too")
        self.assertTrue((self.project / ".roo/rules-persistent-builder/auto-continue.md").exists(),
                        "the builder's own rules must still be there")
        modes = [m["slug"] for m in json.loads((self.project / ".roomodes").read_text())["customModes"]]
        self.assertNotIn("code", modes, "Zoo's built-in modes are not ours to redefine")

    def test_an_old_workspace_wide_rule_file_is_cleaned_up(self):
        shared = self.project / ".roo/rules/persistent-mode.md"
        shared.parent.mkdir(parents=True)
        shared.write_text("# Persistent Mode Instructions (v1.7.0)\nold rules\n")
        res = run("--project", str(self.project), "--tool", "zoo-code")
        self.assertIn("removed .roo/rules/persistent-mode.md", res.stdout)
        self.assertFalse(shared.exists())

    def test_workspace_rules_is_the_opt_in(self):
        res = run("--project", str(self.project), "--tool", "zoo-code", "--workspace-rules")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue((self.project / ".roo/rules/persistent-mode.md").exists())

    def test_an_upgrade_refreshes_our_rule_files_in_place(self):
        """Old rule files must not survive an upgrade behind a .new file nobody merges."""
        run("--project", str(self.project), "--tool", "zoo-code")
        rule = self.project / ".roo/rules-persistent-builder/auto-continue.md"
        rule.write_text("OLD RULES FROM v1.7\n")
        res = run("--project", str(self.project), "--tool", "zoo-code", "--update")
        self.assertIn("updated", res.stdout)
        self.assertNotIn("OLD RULES FROM v1.7", rule.read_text(), "the old rule file is still what the mode reads")
        self.assertFalse((self.project / ".roo/rules-persistent-builder/auto-continue.md.new").exists())

    def test_an_upgrade_refreshes_the_mode_definitions_by_slug(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        p = self.project / ".roomodes"
        d = json.loads(p.read_text())
        for m in d["customModes"]:
            if m["slug"] == "persistent-builder":
                m["customInstructions"] = "OLD v1.6 INSTRUCTIONS"
        p.write_text(json.dumps(d))
        res = run("--project", str(self.project), "--tool", "zoo-code", "--update")
        self.assertIn("refreshed persistent-builder", res.stdout)
        modes = {m["slug"]: m for m in json.loads(p.read_text())["customModes"]}
        self.assertNotIn("OLD v1.6", modes["persistent-builder"]["customInstructions"])

    def test_uninstall_removes_our_files_and_keeps_your_notes(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        notes = self.project / ".persistent-mode/TASKS.md"
        notes.write_text(notes.read_text() + "\nmy own goal\n")
        roomodes = self.project / ".roomodes"
        data = json.loads(roomodes.read_text())
        data["customModes"].append({"slug": "my-own-mode", "name": "Mine", "roleDefinition": "x",
                                    "description": "d", "whenToUse": "w", "customInstructions": "c",
                                    "groups": ["read"]})
        roomodes.write_text(json.dumps(data))
        res = run("--project", str(self.project), "--uninstall")
        self.assertIn("my own goal", notes.read_text(), "uninstall deleted the user's notes")
        self.assertFalse((self.project / ".roo/rules-persistent-builder/auto-continue.md").exists())
        self.assertFalse((self.project / ".persistent-mode/playbooks").exists())
        slugs = [m["slug"] for m in json.loads(roomodes.read_text())["customModes"]]
        self.assertEqual(slugs, ["my-own-mode"], "our modes were left behind, or the user's were removed")
        self.assertIn("kept", res.stdout)

    def test_uninstall_purge_takes_everything(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        run("--project", str(self.project), "--uninstall", "--purge")
        self.assertFalse((self.project / ".persistent-mode").exists())
        self.assertFalse((self.project / ".roomodes").exists())

    def test_clean_removes_the_leftovers_of_an_upgrade(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        (self.project / ".persistent-mode/prompts/think.md.new").write_text("stale")
        (self.project / ".persistent-mode/prompts/continue.md.bak").write_text("stale")
        (self.project / ".roomodes.new").write_text("{}")
        (self.project / ".roo/rules").mkdir(parents=True, exist_ok=True)
        res = run("--project", str(self.project), "--update", "--clean")
        self.assertIn("removed leftovers", res.stdout)
        for gone in (".persistent-mode/prompts/think.md.new", ".persistent-mode/prompts/continue.md.bak",
                     ".roomodes.new", ".roo/rules"):
            self.assertFalse((self.project / gone).exists(), f"{gone} survived --clean")

    def test_an_edited_prompt_is_updated_and_kept_as_bak(self):
        run("--project", str(self.project))
        edited = self.project / ".persistent-mode/prompts/continue.md"
        edited.write_text("my own edit\n")
        res = run("--project", str(self.project), "--update")
        self.assertIn("updated", res.stdout)
        self.assertEqual(edited.read_text() == "my own edit\n", False, "the release version replaces it")
        self.assertEqual(edited.with_suffix(".md.bak").read_text(), "my own edit\n", "your edit is kept beside it")
        self.assertFalse(edited.with_suffix(".md.new").exists(), "no merge-by-hand step any more")

    def test_an_upgrade_refreshes_our_rule_files_in_place(self):
        """Old rule files must not survive an upgrade behind a .new file nobody merges."""
        run("--project", str(self.project), "--tool", "zoo-code")
        rule = self.project / ".roo/rules-persistent-builder/auto-continue.md"
        rule.write_text("OLD RULES FROM v1.7\n")
        res = run("--project", str(self.project), "--tool", "zoo-code", "--update")
        self.assertIn("updated", res.stdout)
        self.assertNotIn("OLD RULES FROM v1.7", rule.read_text(), "the old rule file is still what the mode reads")
        self.assertFalse((self.project / ".roo/rules-persistent-builder/auto-continue.md.new").exists())

    def test_an_upgrade_refreshes_the_mode_definitions_by_slug(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        p = self.project / ".roomodes"
        d = json.loads(p.read_text())
        for m in d["customModes"]:
            if m["slug"] == "persistent-builder":
                m["customInstructions"] = "OLD v1.6 INSTRUCTIONS"
        p.write_text(json.dumps(d))
        res = run("--project", str(self.project), "--tool", "zoo-code", "--update")
        self.assertIn("refreshed persistent-builder", res.stdout)
        modes = {m["slug"]: m for m in json.loads(p.read_text())["customModes"]}
        self.assertNotIn("OLD v1.6", modes["persistent-builder"]["customInstructions"])

    def test_uninstall_removes_our_files_and_keeps_your_notes(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        notes = self.project / ".persistent-mode/TASKS.md"
        notes.write_text(notes.read_text() + "\nmy own goal\n")
        roomodes = self.project / ".roomodes"
        data = json.loads(roomodes.read_text())
        data["customModes"].append({"slug": "my-own-mode", "name": "Mine", "roleDefinition": "x",
                                    "description": "d", "whenToUse": "w", "customInstructions": "c",
                                    "groups": ["read"]})
        roomodes.write_text(json.dumps(data))
        res = run("--project", str(self.project), "--uninstall")
        self.assertIn("my own goal", notes.read_text(), "uninstall deleted the user's notes")
        self.assertFalse((self.project / ".roo/rules-persistent-builder/auto-continue.md").exists())
        self.assertFalse((self.project / ".persistent-mode/playbooks").exists())
        slugs = [m["slug"] for m in json.loads(roomodes.read_text())["customModes"]]
        self.assertEqual(slugs, ["my-own-mode"], "our modes were left behind, or the user's were removed")
        self.assertIn("kept", res.stdout)

    def test_uninstall_purge_takes_everything(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        run("--project", str(self.project), "--uninstall", "--purge")
        self.assertFalse((self.project / ".persistent-mode").exists())
        self.assertFalse((self.project / ".roomodes").exists())

    def test_clean_removes_the_leftovers_of_an_upgrade(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        (self.project / ".persistent-mode/prompts/think.md.new").write_text("stale")
        (self.project / ".persistent-mode/prompts/continue.md.bak").write_text("stale")
        (self.project / ".roomodes.new").write_text("{}")
        (self.project / ".roo/rules").mkdir(parents=True, exist_ok=True)
        res = run("--project", str(self.project), "--update", "--clean")
        self.assertIn("removed leftovers", res.stdout)
        for gone in (".persistent-mode/prompts/think.md.new", ".persistent-mode/prompts/continue.md.bak",
                     ".roomodes.new", ".roo/rules"):
            self.assertFalse((self.project / gone).exists(), f"{gone} survived --clean")

    def test_every_mode_refuses_to_trust_a_finished_mark(self):
        """Field bug: a new chat read an old TASKS.md, saw [x], and reported the task done - the file was deleted."""
        run("--project", str(self.project), "--tool", "zoo-code")
        for rel in (".roo/rules-persistent-builder/auto-continue.md",
                    ".roo/rules-persistent-booster/booster.md",
                    ".roo/rules-persistent-director/director.md"):
            text = (self.project / rel).read_text().lower()
            self.assertIn("stale state", text, f"{rel} does not check the artifact exists")
        modes = {m["slug"]: m for m in json.loads((self.project / ".roomodes").read_text())["customModes"]}
        for slug in ("persistent-builder", "persistent-builder-lite", "persistent-booster", "persistent-director"):
            self.assertIn("stale state", modes[slug]["customInstructions"].lower(),
                          f"{slug} trusts TASKS.md on its own")

    def test_the_booster_ships_for_every_tool_that_has_modes(self):
        """Asked: does a new mode reach the other integrations? It does not if nobody installs its file."""
        paths = {
            "claude-code": ".claude/skills/persistent-booster/SKILL.md",
            "cline": ".clinerules/workflows/persistent-booster.md",
            "kilo": ".kilo/agents/persistent-booster.md",
            "antigravity": ".agents/workflows/persistent-booster.md",
            "zoo-code": ".roo/rules-persistent-booster/booster.md",
        }
        for tool, rel in paths.items():
            project = self.project / tool
            run("--project", str(project), "--tool", tool)
            f = project / rel
            self.assertTrue(f.exists(), f"{tool} has no booster file at {rel}")
            text = " ".join(f.read_text().split()).lower()
            self.assertIn("round 0", text, f"{tool}: the booster file does not start from the user's ask")
            self.assertIn("3 refine rounds", text, f"{tool}: the booster file has no round cap")

    def test_the_booster_is_a_prompt_where_the_tool_has_no_modes(self):
        """Cursor, Copilot, Gemini and Devin have no mode concept, so the booster ships as a prompt, not a mode."""
        for tool in ("cursor", "copilot", "gemini", "devin"):
            project = self.project / tool
            run("--project", str(project), "--tool", tool)
            self.assertTrue((project / ".persistent-mode/prompts/booster.md").exists(),
                            f"{tool} installs no booster prompt")
            self.assertFalse(list(project.glob("**/persistent-booster*")), f"{tool} invented a mode file")

    def test_every_target_says_what_a_handed_tool_is_for(self):
        """Browser / preview / MCP access: verify with it, do not turn it into browsing and installs."""
        for tool in ("zoo-code", "claude-code", "cline", "kilo", "antigravity", "cursor", "copilot", "gemini",
                     "devin"):
            project = self.project / tool
            run("--project", str(project), "--tool", tool)
            text = " ".join(p.read_text() for p in project.rglob("*")
                            if p.is_file() and p.suffix in (".md", ".mdc", ".json", "")).lower()
            self.assertIn("instead of asking a human to look", " ".join(text.split()), f"{tool} has no verify rule")
            self.assertIn("not a licence", " ".join(text.split()), f"{tool} has no tool-creep rule")

    def test_the_booster_mode_is_installed_and_stays_smaller_than_the_builder(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        modes = {m["slug"]: m for m in json.loads((self.project / ".roomodes").read_text())["customModes"]}
        booster = modes["persistent-booster"]
        rules = self.project / ".roo/rules-persistent-booster/booster.md"
        self.assertTrue(rules.exists(), "the booster mode is installed without its loop file")
        total = len(booster["customInstructions"]) + len(rules.read_text())
        builder_rules = self.project / ".roo/rules-persistent-builder/auto-continue.md"
        builder_total = (len(modes["persistent-builder"]["customInstructions"])
                         + len(builder_rules.read_text()))
        self.assertLess(total, builder_total / 2,
                        "the booster must stay well under half the builder's instruction weight")
        self.assertLess(len(booster["customInstructions"]), len(modes["persistent-builder"]["customInstructions"]))

    def test_the_booster_loop_is_bounded(self):
        """'Keep improving' without a stop rule is how an agent ruins a project. The caps must be in the text."""
        run("--project", str(self.project), "--tool", "zoo-code")
        text = " ".join((self.project / ".roo/rules-persistent-booster/booster.md").read_text().split()).lower()
        for must in ("3 refine rounds", "weakest", "re-measure", "stop the loop the moment"):
            self.assertIn(must, text, f"the booster loop is unbounded: {must} is missing")
        for forbidden in ("go further", "no new dependency", "weaken"):
            self.assertIn(forbidden, text)

    def test_the_lite_mode_is_short_enough_for_a_small_model(self):
        """38 KB of rules is why a free model followed the rules instead of the user. The lite mode fixes that."""
        run("--project", str(self.project), "--tool", "zoo-code")
        modes = {m["slug"]: m for m in json.loads((self.project / ".roomodes").read_text())["customModes"]}
        lite = modes["persistent-builder-lite"]["customInstructions"]
        self.assertLess(len(lite), 1200, "the lite mode must stay around 200 words")
        self.assertIn("user's message is the spec", lite)
        self.assertGreater(len(modes["persistent-builder"]["customInstructions"]), len(lite))

    def test_lite_install_writes_no_rule_files_at_all(self):
        res = run("--project", str(self.project), "--lite")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertFalse((self.project / ".roo").exists(), "lite mode must not install 26 KB of rules")
        slugs = [m["slug"] for m in json.loads((self.project / ".roomodes").read_text())["customModes"]]
        self.assertEqual(slugs, ["persistent-builder-lite"])
        self.assertTrue((self.project / ".persistent-mode/TASKS.md").exists())

    def test_explain_reports_what_each_mode_injects(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        res = run("--project", str(self.project), "--explain")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("per message", res.stdout)
        self.assertIn("persistent-builder-lite", res.stdout)
        self.assertIn("KB", res.stdout)

    def test_zoo_install_never_deletes_a_users_own_mode(self):
        (self.project / ".roomodes").write_text(json.dumps({"customModes": [
            {"slug": "my-mode", "name": "Mine", "roleDefinition": "stay", "groups": ["read"]}]}, indent=2))
        run("--project", str(self.project), "--tool", "zoo-code")
        run("--project", str(self.project), "--tool", "zoo-code", "--update")
        slugs = [m["slug"] for m in json.loads((self.project / ".roomodes").read_text())["customModes"]]
        self.assertIn("my-mode", slugs)
        self.assertEqual(slugs.count("persistent-builder"), 1, "a merge must never duplicate a mode")

    def test_it_never_puts_a_mode_yaml_or_a_task_file_in_the_root(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        for forbidden in ("TASKS.md", "AGENTS.md", "persistent-builder.yaml", "import", ".roomodes.tmp"):
            with self.subTest(file=forbidden):
                self.assertFalse((self.project / forbidden).exists(), f"{forbidden} landed in the project root")

    def test_it_creates_a_gitignore_when_the_project_has_none(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        text = (self.project / ".gitignore").read_text()
        self.assertIn(".persistent-mode/", text)
        self.assertIn("not part of your repository", text)

    def test_it_extends_an_existing_gitignore_without_duplicating(self):
        (self.project / ".gitignore").write_text("node_modules/\ndist/\n")
        run("--project", str(self.project), "--tool", "zoo-code")
        run("--project", str(self.project), "--tool", "zoo-code", "--update")
        text = (self.project / ".gitignore").read_text()
        self.assertTrue(text.startswith("node_modules/\ndist/\n"), "the user's own lines come first, unchanged")
        self.assertEqual(text.count(".persistent-mode/"), 1, "the entry must be added exactly once")

    def test_no_gitignore_leaves_the_users_file_alone(self):
        res = run("--project", str(self.project), "--tool", "zoo-code", "--no-gitignore")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertFalse((self.project / ".gitignore").exists())
        # and git still sees nothing, because the job folder hides itself
        subprocess.run(["git", "-C", str(self.project), "add", "-A"], capture_output=True)
        status = subprocess.run(["git", "-C", str(self.project), "status", "--porcelain", "--", ".persistent-mode"],
                                capture_output=True, text=True).stdout
        self.assertEqual(status.strip(), "")

    def test_the_job_is_invisible_to_git(self):
        run("--project", str(self.project), "--tool", "zoo-code")
        subprocess.run(["git", "-C", str(self.project), "add", "-A"], capture_output=True)
        status = subprocess.run(["git", "-C", str(self.project), "status", "--porcelain", "--", ".persistent-mode"],
                                capture_output=True, text=True).stdout
        self.assertEqual(status.strip(), "")

    def test_update_keeps_the_users_task_and_gates(self):
        run("--project", str(self.project))
        (self.project / ".persistent-mode/TASKS.md").write_text("# mine\n- [ ] keep\n")
        (self.project / ".persistent-mode/GATES").write_text("true\n")
        res = run("--project", str(self.project), "--tool", "zoo-code", "--update")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue((self.project / ".persistent-mode/TASKS.md").read_text().startswith("# mine"))
        self.assertEqual((self.project / ".persistent-mode/GATES").read_text(), "true\n")

    def test_check_reports_a_missing_gates_file(self):
        run("--project", str(self.project))
        (self.project / ".persistent-mode/GATES").unlink()
        res = run("--project", str(self.project), "--check")
        self.assertEqual(res.returncode, 1)
        self.assertIn("MISSING", res.stdout)

    def test_an_unknown_tool_is_refused_clearly(self):
        res = run("--project", str(self.project), "--tool", "not-an-editor")
        self.assertEqual(res.returncode, 2)
        self.assertIn("unknown tool", res.stdout)

    def test_it_detects_the_tool_already_in_the_project(self):
        (self.project / ".clinerules").mkdir()
        run("--project", str(self.project))
        self.assertTrue((self.project / ".clinerules/persistent-mode.md").exists(),
                        "an existing Cline project should get the Cline rule file")


class PackageTests(unittest.TestCase):
    """One zip. Two was one too many, and an empty-looking folder is worse."""

    def test_release_holds_exactly_one_zip_and_nothing_else(self):
        subprocess.run([sys.executable, str(REPO / "scripts/package.py")], capture_output=True, check=True)
        entries = sorted(p.name for p in (REPO / "release").iterdir())
        self.assertEqual(len(entries), 1, f"release should hold one file, found {entries}")
        self.assertTrue(entries[0].endswith(".zip"))

    def test_the_helper_installs_into_the_folder_you_stand_in(self):
        """No folder names, no home scanning: the project is the current directory."""
        script = REPO / "scripts" / "install-persistent-mode.sh"
        self.assertTrue(script.exists())
        res = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        text = script.read_text()
        for forbidden in ("Downloads", "Desktop", "find \"$HOME\"", "/home/"):
            self.assertNotIn(forbidden, text, f"the helper must not assume {forbidden}")
        self.assertNotIn("find \"$HOME\"", text, "it must not scan the home folder")
        for promise in ("--self-test", "$PWD", "--check"):
            self.assertIn(promise, text)

    def test_the_helper_installs_where_it_is_run(self):
        script = REPO / "scripts" / "install-persistent-mode.sh"
        tmp = pathlib.Path(tempfile.mkdtemp())
        try:
            project = tmp / "some" / "project"
            project.mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(project)], check=False)
            res = subprocess.run(["bash", str(script)], cwd=project, capture_output=True, text=True,
                                 timeout=600, input="1\n")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue((project / ".persistent-mode/TASKS.md").exists())
            self.assertFalse((project / "persistent-mode-1.7.1").exists(), "the kit must not be left behind")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_the_zip_unpacks_to_one_folder_with_one_readme(self):
        subprocess.run([sys.executable, str(REPO / "scripts/package.py")], capture_output=True, check=True)
        archive = next((REPO / "release").glob("*.zip"))
        with zipfile.ZipFile(archive) as z:
            names = z.namelist()
        self.assertEqual(len({n.split("/")[0] for n in names}), 1, "the zip must unpack to one folder")
        inner = [n.split("/", 1)[1] for n in names if "/" in n]
        self.assertIn("README.md", inner)
        self.assertIn("install.py", inner)
        self.assertIn("payload/.gitignore", inner)
        self.assertNotIn(".persistent-mode/TASKS.md", inner)
        self.assertFalse([n for n in inner if n.startswith(".persistent-mode")],
                         "the kit must not contain a folder that looks like a job")
        self.assertIn("import/persistent-builder.yaml", inner)
        self.assertFalse([n for n in inner if n.endswith(".md") and n != "README.md"
                          and not n.startswith(("tool-files/", "payload/"))])

    def test_the_kit_carries_the_helper_under_the_one_name(self):
        subprocess.run([sys.executable, str(REPO / "scripts/package.py")], capture_output=True, check=True)
        archive = next((REPO / "release").glob("*.zip"))
        with zipfile.ZipFile(archive) as z:
            names = z.namelist()
        helpers = [n for n in names if n.endswith(".sh") and n.count("/") == 1]
        self.assertEqual([h.split("/", 1)[1] for h in helpers], ["install-persistent-mode.sh"],
                         "one helper, one name: a second spelling is the two-zip mistake again")
        self.assertTrue(any(n.endswith("persistent-mode-%.1f.sh" % 0) or n.endswith("install-persistent-mode.sh")
                            for n in names))

    def test_the_installer_works_from_the_unpacked_kit(self):
        subprocess.run([sys.executable, str(REPO / "scripts/package.py")], capture_output=True, check=True)
        archive = next((REPO / "release").glob("*.zip"))
        tmp = pathlib.Path(tempfile.mkdtemp())
        try:
            with zipfile.ZipFile(archive) as z:
                z.extractall(tmp)
            kit = next(p for p in tmp.iterdir() if p.is_dir())
            project = tmp / "proj"
            project.mkdir()
            res = subprocess.run([sys.executable, str(kit / "install.py"), "--project", str(project),
                                  "--tool", "zoo-code"], capture_output=True, text=True, timeout=300)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue((project / ".persistent-mode/prompts/think.md").exists())
            self.assertTrue((project / ".roo/rules-persistent-builder/auto-continue.md").exists())
            self.assertEqual(sorted(p.name for p in project.iterdir()),
                             [".gitignore", ".persistent-mode", ".roo", ".roomodes"])
            self.assertTrue(json.loads((project / ".roomodes").read_text())["customModes"],
                            "the kit must install the modes too, not just the repo")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
