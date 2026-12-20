"""The loop must pick a sensible playbook from the task text and the files present, without a model call."""
import importlib.util
import pathlib
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent


def load_loop():
    spec = importlib.util.spec_from_file_location("run_loop_under_test", REPO / "loop" / "run_loop.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class DetectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.mod = load_loop()
        self.mod.ROOT = self.tmp
        (self.tmp / "state").mkdir()

    def detect(self, tasks_text, files=()):
        (self.tmp / "TASKS.md").write_text(tasks_text)
        for name in files:
            (self.tmp / name).write_text("")
        return self.mod.detect_playbook()

    def test_storefront_is_web_app(self):
        self.assertEqual(self.detect("Build an e-commerce storefront with a cart and checkout.", ["index.html"]), "web-app")

    def test_three_js_game_is_3d(self):
        self.assertEqual(self.detect("Build a 3D game that runs in the browser with three.js, characters and levels."),
                         "browser-3d-game")

    def test_cli_tool(self):
        self.assertEqual(self.detect("A command line tool that converts files, plus a library.", ["pyproject.toml"]),
                         "cli-tool")

    def test_fallback_is_generic(self):
        self.assertEqual(self.detect("Write a migration plan for the old database."), "generic")

    def test_playbook_file_exists_for_each_name(self):
        for name in self.mod.PLAYBOOKS:
            self.assertTrue((REPO / "playbooks" / f"{name}.md").exists(), name)


if __name__ == "__main__":
    unittest.main()
