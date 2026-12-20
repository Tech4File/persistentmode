"""Conformance: every target must carry the current rules, and generated files must match their source.

This is the test that stops the project rotting. Every improvement made in one place has to reach every
tool, or one of these fails.
"""
import json
import pathlib
import re
import subprocess
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent


class AuditTests(unittest.TestCase):
    def run_audit(self, *args):
        return subprocess.run([sys.executable, "scripts/audit.py", *args], cwd=REPO,
                              capture_output=True, text=True, timeout=300)

    def test_every_installed_target_carries_every_rule(self):
        res = self.run_audit()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_sources_carry_the_rules_too(self):
        res = self.run_audit("--src")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_audit_json_is_parseable_and_lists_all_targets(self):
        res = self.run_audit("--json")
        data = json.loads(res.stdout)
        self.assertGreaterEqual(len(data["results"]), 9)
        self.assertTrue(all("ok" in v for v in data["results"].values()))


class NotVacuousTests(unittest.TestCase):
    """The auditor must actually fail when a rule is missing, or the green result means nothing."""

    def setUp(self):
        sys.path.insert(0, str(REPO / "scripts"))
        import audit
        self.audit = audit

    def test_a_complete_text_passes(self):
        text = (REPO / "prompts" / "portable.md").read_text()
        self.assertEqual(self.audit.check_text(text, "builder"), {})

    def test_removing_one_rule_flags_exactly_that_rule(self):
        text = (REPO / "prompts" / "portable.md").read_text().replace("VERIFY.log", "a log")
        missing = self.audit.check_text(text, "builder")
        self.assertIn("verify_log", missing)

    def test_a_weak_text_fails_many_rules(self):
        missing = self.audit.check_text("just do your best and tell me when done", "builder")
        self.assertGreaterEqual(len(missing), 8)
        self.assertIn("no_weaken_tests", missing)
        self.assertIn("playbook", missing)

    def test_director_rules_are_checked_separately(self):
        b = self.audit.check_text((REPO / "prompts" / "portable.md").read_text(), "director")
        self.assertIn("verdict_format", b)  # the builder prompt must not pass as a director prompt


class ReadmeTests(unittest.TestCase):
    """The quick start was still telling people to unzip 1.7.4 in v1.12: a command that cannot work."""

    def test_no_readme_command_names_a_version_that_is_not_current(self):
        version = (REPO / "VERSION").read_text().strip()
        for rel in ("README.md", "templates/KIT-README.md", "install/README.md", "install/UPGRADE.md"):
            f = REPO / rel
            if not f.exists():
                continue
            for m in re.finditer(r"persistent-mode-\d+\.\d+\.\d+", f.read_text()):
                self.assertEqual(m.group(0), f"persistent-mode-{version}",
                                 f"{rel} tells the reader to use {m.group(0)}, but VERSION is {version}")

    def test_the_quick_start_works_without_knowing_the_version(self):
        for rel in ("README.md", "templates/KIT-README.md"):
            text = (REPO / rel).read_text()
            self.assertIn("unzip persistent-mode-*.zip", text, f"{rel} has no version-free unzip command")
            self.assertIn("bash persistent-mode-*/install-persistent-mode.sh", text, f"{rel} has no version-free install")

    def test_the_readme_carries_the_legal_notices_it_must(self):
        text = " ".join((REPO / "README.md").read_text().split()).lower()
        for must in ("not affiliated", "trademark", "no warranty", "accept no liability",
                     "tokens, api quota, time and money", "persistent mode", "chatgpt", "no network calls of its own",
                     "public domain", "no copyright is claimed"):
            self.assertIn(must, text, f"README lost a legal point: {must}")
        self.assertTrue((REPO / "LICENSE").exists(), "no LICENSE file")

    def test_the_licence_claims_no_copyright_and_imposes_nothing(self):
        """The project is public domain on purpose: no copyright line, no conditions on use, no attribution."""
        licence = (REPO / "LICENSE").read_text().lower()
        self.assertIn("public domain", licence)
        self.assertIn("unlicense", licence)
        for forbidden in ("copyright (c)", "copyright ©", "all rights reserved", "permission is hereby granted"):
            self.assertNotIn(forbidden, licence, f"the licence claims something: {forbidden}")
        readme = " ".join((REPO / "README.md").read_text().split()).lower()
        self.assertNotIn("copyright ©", readme)
        self.assertNotIn("all rights reserved", readme)
        self.assertIn("no conditions", readme)

    def test_no_private_workspace_names_or_paths_reach_the_docs(self):
        """Example paths must be generic. A real folder name from someone's machine is not documentation."""
        generic = {"code", "projects", "work", "src", "repos", "Documents", "Desktop", "Downloads",
                   ".roo", ".persistent-mode", ".claude", ".cline", ".kilo", ".agents", ".cursor", ".gemini"}
        private = ("khata",)      # real workspace names that must never appear again
        offenders = []
        for f in REPO.rglob("*"):
            if not f.is_file() or f.suffix not in {".md", ".py", ".sh", ".txt", ".json", ".yaml", ".mdc"}:
                continue
            if any(part in {".git", "release", "examples", "tests", "__pycache__"} for part in f.parts):
                continue
            text = f.read_text(errors="ignore")
            low = text.lower()
            for name in private:
                if name in low:
                    offenders.append(f"{f.relative_to(REPO)}: private name '{name}'")
            for m in re.finditer(r"~/([A-Za-z.][\w.-]*)", text):
                if m.group(1) in generic or m.group(1).startswith(".persistent-mode"):
                    continue
                else:
                    offenders.append(f"{f.relative_to(REPO)}: non-generic example path '{m.group(0)}'")
        self.assertEqual(offenders, [], "example paths must be generic:\n" + "\n".join(sorted(set(offenders))))

    def test_public_docs_carry_no_internal_test_environment_notes(self):
        """A README is read by strangers. Notes about the machine that wrote it are not part of the product."""
        banned = ("short answer:", "honestly", "sandbox has no", "this repository's sandbox", "nobody clicked", "field report",
                  "your own transcripts", "real transcripts", "you have seen in this project",
                  "in this chat", "our chat", "conversation", "embarrassing", "sorry", "I ran", "we ran",
                  "your test", "run it once on your own project and watch")
        for rel in ("README.md", "templates/KIT-README.md", "install/README.md"):
            f = REPO / rel
            if not f.exists():
                continue
            text = " ".join(f.read_text().split()).lower()
            for phrase in banned:
                self.assertNotIn(phrase.lower(), text, f"{rel} contains an internal note: '{phrase}'")

    def test_the_readme_says_where_it_was_tested(self):
        text = " ".join((REPO / "README.md").read_text().split()).lower()
        self.assertIn("zoo code", text)
        self.assertIn("roo code clone", text)
        self.assertIn("platform reports are welcome", text)
        self.assertIn("uninstall", text)


class GeneratorTests(unittest.TestCase):
    def test_generated_integrations_match_the_portable_prompt(self):
        res = subprocess.run([sys.executable, "scripts/build_integrations.py", "--check"], cwd=REPO,
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_portable_prompt_covers_every_builder_rule(self):
        sys.path.insert(0, str(REPO / "scripts"))
        import audit
        text = " ".join((REPO / "prompts" / "portable.md").read_text().split())
        import re
        missing = [k for k, (pattern, label, needed) in audit.RULES.items()
                   if needed in ("builder", "both") and not re.search(pattern, text, re.I)]
        self.assertEqual(missing, [], f"portable prompt is missing: {missing}")


class AbsolutePathTests(unittest.TestCase):
    def test_no_rule_file_hardcodes_a_user_path(self):
        """Rules are installed into other people's projects; a hardcoded home path would be wrong there."""
        bad = []
        docs = [REPO / "README.md", REPO / "templates" / "KIT-README.md"]
        docs += list((REPO / "docs").glob("*.md")) + list((REPO / "install").rglob("*.md"))
        for path in list((REPO / "prompts").glob("*.md")) + list((REPO / "skills").rglob("*.md")) + \
                list((REPO / "integrations").rglob("*.md")) + [d for d in docs if d.exists()]:
            text = path.read_text()
            for needle in ("/home/user", "C:\\Users", "/Users/"):
                if needle in text:
                    bad.append(f"{path.relative_to(REPO)}: {needle}")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
