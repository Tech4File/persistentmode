"""Failure classification: the loop has to tell a throttle apart from a wrong API key."""
import importlib.util
import pathlib
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent


def load_loop():
    spec = importlib.util.spec_from_file_location("run_loop_failures", REPO / "loop" / "run_loop.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ClassifyTests(unittest.TestCase):
    def setUp(self):
        self.mod = load_loop()

    def kind(self, text, code=1):
        return self.mod.classify_failure(text, code)

    def test_success_is_never_a_failure(self):
        self.assertEqual(self.kind("Error: rate limit exceeded", 0), "ok")

    def test_rate_limits(self):
        for text in (
            "Error code: 429 - rate_limit_error",
            "429 Too Many Requests",
            "You have exceeded your current quota",
            "resource_exhausted: try again later",
            "API Error: 529 overloaded_error",
            "Rate limit reached for gpt-4o in organization org-abc",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.kind(text), "rate_limit")

    def test_transient(self):
        for text in (
            "503 Service Unavailable",
            "502 Bad Gateway",
            "fetch failed: ECONNRESET",
            "socket hang up",
            "Request timed out after 600s",
            "connection reset by peer",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.kind(text), "transient")

    def test_auth_is_not_retryable(self):
        for text in (
            "401 Unauthorized",
            "invalid_api_key",
            "authentication_error: no credentials found",
            "403 Forbidden",
            "insufficient_quota: billing hard limit reached",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.kind(text), "auth")

    def test_context_overflow(self):
        for text in (
            "This model's maximum context length is 128000 tokens",
            "prompt is too long: 210000 tokens > 200000 maximum",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.kind(text), "context")

    def test_ordinary_crash_is_just_a_failure(self):
        self.assertEqual(self.kind("python3: can't open file 'app.py': No such file or directory"), "failed")
        self.assertEqual(self.kind("ModuleNotFoundError: No module named 'requests'"), "failed")

    def test_retryable_set_matches_what_the_runner_waits_for(self):
        self.assertEqual(set(self.mod.RETRYABLE), {"rate_limit", "transient"})
        for kind in ("auth", "context", "failed"):
            self.assertEqual(self.mod.ADVICE.get(kind) is not None, kind != "failed")


if __name__ == "__main__":
    unittest.main()
