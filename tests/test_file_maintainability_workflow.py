"""Run the commands of the reusable file-size workflow as GitHub would (contract, sections 4 and 5)."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import verify

WORKFLOW = verify.read_yaml((ROOT / ".github/workflows/file-maintainability.yml").read_text(encoding="utf-8"))
STEPS = WORKFLOW["jobs"]["report"]["steps"]
GUARD, HUB, CALLER, _, REPORT = STEPS


class Workflow(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="hub workflow ")
        self.addCleanup(folder.cleanup)
        self.caller = Path(folder.name, "caller")
        self.caller.mkdir()
        Path(folder.name, "hub").symlink_to(ROOT)
        self.git("init", "-q")
        policy = ROOT / "tests/file_maintainability/policies/pageworks.json"
        (self.caller / "policy.json").write_bytes(policy.read_bytes())
        self.base = self.commit("small.py", "x = 1\n")
        self.head = self.commit("large.py", "x = 1\n" * 20_000)

    def git(self, *args):
        identity = ("-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false")
        return subprocess.check_output(["git", *identity, *args], cwd=self.caller, text=True).strip()

    def commit(self, name, text):
        (self.caller / name).write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", name)
        return self.git("rev-parse", "HEAD")

    def run_step(self, step, **env):
        return subprocess.run(["bash", "-e", "-c", step["run"]], cwd=self.caller, env={**os.environ, **env},
                              capture_output=True, text=True, check=False)

    def report(self, **env):
        return self.run_step(REPORT, **{"BASE_SHA": self.base, "HEAD_SHA": self.head, "POLICY": "policy.json", **env})

    def test_a_critical_finding_passes(self):
        result = self.report()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([(f["path"], f["severity"]) for f in json.loads(result.stdout)], [("large.py", "critical")])

    def test_a_report_that_cannot_run_fails(self):
        for env in ({"BASE_SHA": "0" * 40}, {"BASE_SHA": ""}, {"POLICY": "none.json"}, {"POLICY": ""}):
            with self.subTest(env):
                result = self.report(**env)
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                self.assertIn("comparison unavailable", result.stderr)

    def test_an_unknown_workflow_commit_stops_the_job(self):
        self.assertEqual(self.run_step(GUARD, HUB_SHA="a" * 40).returncode, 0)
        for value in ("", "main", "a" * 39):
            with self.subTest(value):
                self.assertEqual(self.run_step(GUARD, HUB_SHA=value).returncode, 2)

    def test_the_checker_comes_from_the_commit_of_the_workflow(self):
        self.assertEqual(GUARD["env"]["HUB_SHA"], HUB["with"]["ref"])
        self.assertEqual(HUB["with"]["repository"], "Irvantri-Standards/standards-hub")
        self.assertEqual(CALLER["with"]["fetch-depth"], "0")
        self.assertEqual((HUB["with"]["path"], CALLER["with"]["path"], REPORT["working-directory"]),
                         ("hub", "caller", "caller"))

    def test_the_report_compares_the_ends_of_the_pull_request(self):
        self.assertEqual(REPORT["env"], {"BASE_SHA": "${{ github.event.pull_request.base.sha }}",
                                         "HEAD_SHA": "${{ github.event.pull_request.head.sha }}",
                                         "POLICY": "${{ inputs.policy }}"})

    def test_no_step_hides_a_failure(self):
        for step in STEPS:
            self.assertFalse({"if", "continue-on-error"} & set(step))


if __name__ == "__main__":
    unittest.main()
