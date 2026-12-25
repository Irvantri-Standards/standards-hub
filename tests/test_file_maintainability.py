"""Tests for scripts/file_maintainability.py against the contract and the recorded reference answers."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "file_maintainability.py"
FIXTURES = ROOT / "tests" / "file_maintainability"
sys.path.insert(0, str(FIXTURES))

import record  # noqa: E402
from fixture_repo import GIT_ENV, build  # noqa: E402

# Loaded by path: the fixture directory has the same name as the script.
spec = importlib.util.spec_from_file_location("shared_file_maintainability", SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

DESIGN = FIXTURES / "policies" / "design.json"


def run(*args, cwd):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], cwd=cwd, capture_output=True,
                          text=True, check=False, env={**os.environ, "GIT_CEILING_DIRECTORIES": str(cwd)})


class RecordedAnswers(unittest.TestCase):
    """The shared checker answers as each repository's own checker did, except where intended.json says otherwise."""

    def test_every_case_for_every_policy(self):
        recorded = json.loads(record.RECORDED.read_text(encoding="utf-8"))
        intended = json.loads((FIXTURES / "intended.json").read_text(encoding="utf-8"))
        errors = {name: {} for name in record.TOOL_DIR}
        with ThreadPoolExecutor() as pool:
            jobs = {name: pool.submit(record.answers, SCRIPT, FIXTURES / "policies" / f"{name}.json",
                                      tool_dir, errors[name]) for name, tool_dir in record.TOOL_DIR.items()}
        for name, job in jobs.items():
            commits, found = job.result()
            self.assertEqual(commits, recorded["commits"])
            old = recorded["answers"][name]
            self.assertEqual(found.keys(), old.keys())
            changes = {**intended["all"], **intended.get(name, {})}
            self.assertLessEqual(changes.keys(), found.keys())
            for case, answer in found.items():
                with self.subTest(policy=name, case=case):
                    expected = changes.get(case, old[case])
                    if "same as" in expected:
                        expected = old[expected["same as"]]
                    self.assertFalse(answer["traceback"])
                    self.assertEqual(answer["exit"], expected["exit"])
                    self.assertEqual(answer["findings"], expected.get("findings"))
                    for text in expected.get("stderr", ()):
                        self.assertIn(text, errors[name][case])
                    if case == "runtime: git missing":
                        self.assertRegex(errors[name][case], r"unavailable.*'git'")


class RepositoryOption(unittest.TestCase):
    """The script runs from here on a checkout elsewhere, as the reusable workflow will run it."""

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="file size ")
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name).resolve()
        cls.repo = cls.base / "caller checkout"
        cls.commits = build(cls.repo)
        cls.answers = json.loads(record.RECORDED.read_text(encoding="utf-8"))["answers"]["design"]

    def assert_unavailable(self, done, cause=""):
        self.assertEqual((done.returncode, done.stdout), (2, ""), done.stderr)
        self.assertIn("comparison unavailable", done.stderr)
        self.assertIn(cause, done.stderr)
        self.assertNotIn("Traceback", done.stderr)

    def test_scans_the_named_checkout_from_its_top_level_or_below(self):
        span = ["--base", self.commits["before"], "--head", self.commits["after"]]
        # A personal setting that shortens paths below the top level must not change the report.
        subprocess.check_call(["git", "config", "diff.relative", "true"], cwd=self.repo)
        for repo in ("caller checkout", "caller checkout/src/components"):
            for args, case in ((["--inventory"], "inventory: top level"), (span, "range: every change")):
                with self.subTest(repo=repo, case=case):
                    done = run(*args, "--repo", repo, "--policy", DESIGN, cwd=self.base)
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertEqual(json.loads(done.stdout), self.answers[case]["findings"])

    def test_a_relative_policy_starts_from_the_current_directory(self):
        (self.base / "policy.json").write_bytes(DESIGN.read_bytes())
        done = run("--inventory", "--repo", self.repo, "--policy", "policy.json", cwd=self.base)
        self.assertEqual(json.loads(done.stdout), self.answers["inventory: top level"]["findings"])

    def test_a_directory_that_is_no_checkout_is_an_error(self):
        (self.base / "plain").mkdir()
        for repo in ("plain", "missing", "caller checkout/seed.md"):
            with self.subTest(repo=repo):
                self.assert_unavailable(run("--inventory", "--repo", repo, "--policy", DESIGN, cwd=self.base))

    def test_an_unusable_policy_is_an_error(self):
        good = json.loads(DESIGN.read_text(encoding="utf-8"))
        cases = {f"without {key}": ({k: v for k, v in good.items() if k != key}, f"missing key '{key}'")
                 for key in ("paths", "exclusions", "lines", "bytes")}
        cases |= {"list": ([], "wrong structure"), "two sizes": ({**good, "bytes": [1, 2]}, "wrong structure"),
                  "text size": ({**good, "bytes": [1, 2, "3"]}, "wrong structure"),
                  "one line limit": ({**good, "lines": {"source": [1]}}, "wrong structure"),
                  "pattern outside a list": ({**good, "paths": {"source": "*.py"}}, "wrong structure")}
        policy = self.base / "bad.json"
        for name, (value, cause) in cases.items():
            with self.subTest(name):
                policy.write_text(json.dumps(value), encoding="utf-8")
                self.assert_unavailable(run("--inventory", "--repo", self.repo, "--policy", policy, cwd=self.base), cause)
        policy.write_bytes(b"\xff")
        self.assert_unavailable(run("--inventory", "--repo", self.repo, "--policy", policy, cwd=self.base))


class ModuleInterface(unittest.TestCase):
    """Tests in the other repositories import the module and replace git()."""

    def test_review_uses_the_replaceable_git_function(self):
        policy = json.loads(DESIGN.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            commits = build(repo)

            def git(*args):
                return subprocess.check_output(["git", *args], cwd=repo, env={**os.environ, **GIT_ENV})

            with patch.object(check, "git", git):
                finding, = check.review(commits["after"], commits["side"], policy)
        self.assertEqual((finding["path"], finding["severity"]), ("diverged/on-side.txt", "review"))
        self.assertEqual(check.measure("prose.md", b"x" * 60000, policy)["severity"], "review")


if __name__ == "__main__":
    unittest.main()
