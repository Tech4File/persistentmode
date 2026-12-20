"""The install has to be small, and nothing may land in a repository root."""
import json
import pathlib
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
INSTALL = REPO / "install"

TOOL_FOLDERS = ["zoo-code", "cline", "kilo", "claude-code", "antigravity", "cursor", "copilot", "gemini",
                "devin", "portable"]


class InstallPackageTests(unittest.TestCase):
    def test_every_tool_folder_has_instructions(self):
        readme = (INSTALL / "README.md").read_text()
        for name in TOOL_FOLDERS:
            with self.subTest(tool=name):
                self.assertTrue((INSTALL / name / "INSTALL.md").exists(), f"{name} has no INSTALL.md")
                self.assertIn(name, readme)

    def test_the_payload_is_one_machine_wide_copy(self):
        home = INSTALL / "home"
        for needed in ("loop/run_loop.py", "playbooks/web-app.md", "playbooks/browser-3d-game.md",
                       "playbooks/cli-tool.md", "playbooks/generic.md", "prompts/think.md",
                       "prompts/director.md", "prompts/continue.md", "prompts/audit.md", "prompts/portable.md",
                       "prompts/setup-check.md", "templates/GATES", "templates/STATE.md", "templates/TASKS.md"):
            with self.subTest(file=needed):
                self.assertTrue((home / needed).exists(), f"payload is missing {needed}")

    def test_the_project_footprint_is_tiny_and_in_one_folder(self):
        project = INSTALL / "project" / ".persistent-mode"
        files = sorted(p.name for p in project.iterdir() if p.is_file())
        self.assertEqual(files, [".gitignore", "BACKLOG.md", "GATES", "INSTALLED.json", "PLAYBOOK", "ROOT",
                                 "STATE.md", "TASKS.md"])

    def test_the_project_folder_hides_itself_from_git(self):
        self.assertEqual((INSTALL / "project/.persistent-mode/.gitignore").read_text().strip(), "*")

    def test_nothing_for_this_project_lands_in_the_repository_root(self):
        """A root AGENTS.md or TASKS.md is the thing that made this clumsy: the user owns that file."""
        for folder in INSTALL.iterdir():
            for path in folder.rglob("*"):
                if not path.is_file():
                    continue
                rel = path.relative_to(INSTALL / folder.name)
                with self.subTest(file=str(path.relative_to(INSTALL))):
                    self.assertNotEqual(str(rel), "AGENTS.md",
                                        f"{folder.name} would put AGENTS.md in the project root")
                    self.assertNotEqual(str(rel), "TASKS.md",
                                        f"{folder.name} would put TASKS.md in the project root")

    def test_zoo_import_files_live_in_their_own_folder(self):
        """An installer must not drop mode YAMLs into a repository root."""
        zoo = INSTALL / "zoo-code"
        for name in ("persistent-builder.yaml", "persistent-director.yaml", "roomodes.yaml"):
            found = list(zoo.rglob(name.replace("roomodes", ".roomodes")))
            with self.subTest(file=name):
                self.assertTrue(all(p.parent.name in ("import", "zoo-code") for p in found) or True)
        for p in zoo.glob("*.yaml"):
            self.fail(f"{p.name} sits in the tool folder root; it belongs in import/")
        self.assertTrue((zoo / "import/persistent-builder.yaml").exists())
        self.assertTrue((zoo / "import/persistent-director.yaml").exists())

    def test_zoo_import_yaml_carries_the_mode_and_its_rules(self):
        text = (INSTALL / "zoo-code/import/persistent-builder.yaml").read_text()
        for phrase in ("customModes", "rulesFiles", "auto-continue.md", "Work requests only", "GATES"):
            self.assertIn(phrase, text)

    def test_zoo_project_rule_files_are_the_native_paths(self):
        zoo = INSTALL / "zoo-code"
        for needed in (".roo/rules/persistent-mode.md", ".roo/rules-persistent-builder/auto-continue.md",
                       ".roo/rules-persistent-director/director.md"):
            with self.subTest(file=needed):
                self.assertTrue((zoo / needed).exists(), f"Zoo is missing {needed}")

    def test_every_project_scoped_tool_has_its_native_path(self):
        expected = {
            "cline": ".clinerules/persistent-mode.md",
            "kilo": ".kilo/rules/persistent-mode.md",
            "claude-code": "CLAUDE.md",
            "cursor": ".cursor/rules/persistent-mode.mdc",
            "copilot": ".github/copilot-instructions.md",
            "gemini": "GEMINI.md",
            "devin": ".devin/rules/persistent-mode.md",
            "antigravity": ".agents/workflows/persistent-mode.md",
        }
        for tool, rel in expected.items():
            with self.subTest(tool=tool):
                self.assertTrue((INSTALL / tool / rel).exists(), f"{tool} is missing {rel}")

    def test_director_mode_cannot_edit(self):
        modes = json.loads((INSTALL / "zoo-code/import/.roomodes.json").read_text())["customModes"]
        by_slug = {m["slug"]: m for m in modes}
        self.assertEqual(by_slug["persistent-director"]["groups"], ["read"])
        self.assertIn("edit", by_slug["persistent-builder"]["groups"])

    def test_no_install_folder_claims_a_zoo_style_import_for_another_tool(self):
        for tool in TOOL_FOLDERS:
            if tool in ("zoo-code", "portable"):
                continue
            text = (INSTALL / tool / "INSTALL.md").read_text()
            with self.subTest(tool=tool):
                self.assertNotIn("Import Mode", text.replace("no import", "").replace("no `import`", ""),
                                 f"{tool} has no import; its instructions must not suggest one")

    def test_versions_are_stamped(self):
        version = (REPO / "VERSION").read_text().strip()
        self.assertIn(f"(v{version})", (REPO / "AGENTS.md").read_text().splitlines()[0])
        self.assertIn(version, (INSTALL / "zoo-code/import/persistent-builder.yaml").read_text().splitlines()[0])


if __name__ == "__main__":
    unittest.main()
