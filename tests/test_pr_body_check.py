"""Tests for scripts/pr_body_check.py: the description, the platform, the dates and the branch name."""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import pr_body_check as pbc

SCRIPT = pbc.ROOT / "scripts" / "pr_body_check.py"
PLATFORMS = ["Claude (Code / Web)", "Codex", "Codex (Multica)", "ChatGPT (Codex / Work / Web)"]
GOOD = """## Risk
- **Platform:** Claude (Code / Web)

Self-re-review pass 1 re-read the diff.

## Status
- **Done:** all of it
- **Not done and why:** nothing
- **Next:** Owner review
"""


class CanonicalPlatformTests(unittest.TestCase):
    def test_reads_table_names_from_real_agents_md(self):
        names = pbc.canonical_platforms((pbc.ROOT / "AGENTS.md").read_text(encoding="utf-8"))
        for expected in ("Claude (Code / Web)", "Claude (Chrome)", "ChatGPT (Work)", "Antigravity"):
            self.assertIn(expected, names)
        self.assertNotIn("Platform", names)


    def test_reads_only_the_table_of_platforms(self):
        table = "| Platform | Role |\n| --- | --- |\n| Codex (Cloud) | x |\n"
        other = "\nAssessed operations:\n\n| Operation | Mode |\n| --- | --- |\n| EXEC:local | direct |\n"
        for text in (table + other, "Text first.\n\n" + table + other, (table + other).replace("\n", "\r\n")):
            with self.subTest(text):
                self.assertEqual(pbc.canonical_platforms(f"### Platforms\n\n{text}\n### Next\n"), ["Codex (Cloud)"])
        self.assertEqual(pbc.canonical_platforms(f"### Platforms\n{other}\n### Next\n"), [])
        self.assertEqual(pbc.canonical_platforms("## Other\n" + table), [])


class CheckBodyTests(unittest.TestCase):
    def test_good_body_passes(self):
        self.assertEqual(pbc.check_body(GOOD, PLATFORMS), [])

    def test_first_line_form_and_context_in_parentheses_pass(self):
        body = GOOD.replace("- **Platform:** Claude (Code / Web)", "Platform: Claude (Code / Web) (Sonnet 5.5)")
        self.assertEqual(pbc.check_body(body, PLATFORMS), [])

    def test_non_canonical_or_prefix_name_fails(self):
        for bad in ("Claude", "Claude Code", "Codexx", "ChatGPT"):
            body = GOOD.replace("Claude (Code / Web)", bad)
            self.assertTrue(any("Platform" in p for p in pbc.check_body(body, PLATFORMS)), bad)

    def test_missing_status_fields_and_self_review_are_each_reported(self):
        body = "Platform: Claude (Code / Web)\n\n## Status\n- **Done:** x\n"
        problems = pbc.check_body(body, PLATFORMS)
        self.assertEqual(len(problems), 3)
        self.assertTrue(any("Not done and why" in p for p in problems))
        self.assertTrue(any("Next" in p for p in problems))
        self.assertTrue(any("self-re-review" in p for p in problems))

    def test_empty_body_fails(self):
        self.assertGreaterEqual(len(pbc.check_body("", PLATFORMS)), 4)

    def test_one_primary_platform_with_other_contributors_passes(self):
        # G01 (v4.0.0) 5.1.5: the opening platform keeps the one Platform field; later contributors are named elsewhere.
        body = GOOD.replace(
            "- **Platform:** Claude (Code / Web)",
            "- **Platform:** Claude (Code / Web)\n- **Other contributors:** ChatGPT (Web) (checkpoint on the issue)\n"
            "- **Previous Platform:** ChatGPT (Web)",
        )
        for surfaces in (False, True):
            self.assertEqual(pbc.check_body(body, PLATFORMS + ["ChatGPT (Web)"], enforce_surfaces=surfaces), [], surfaces)

    def test_a_second_platform_field_still_fails(self):
        body = GOOD.replace("- **Platform:** Claude (Code / Web)", "- **Platform:** Claude (Code / Web)\n- **Platform:** ChatGPT (Web)")
        self.assertIn("Platform: exactly one Platform field is required", pbc.check_body(body, PLATFORMS + ["ChatGPT (Web)"], enforce_surfaces=True))


class HumanAuthorTests(unittest.TestCase):
    def test_a_human_author_needs_no_platform_name(self):
        for value in ("human author", "Human author", "human author (Repository Owner)"):
            for surfaces in (False, True):
                with self.subTest(value, surfaces=surfaces):
                    body = GOOD.replace("Claude (Code / Web)", value)
                    self.assertEqual(pbc.check_body(body, PLATFORMS, enforce_surfaces=surfaces), [])

    def test_the_other_rules_still_apply(self):
        for value in ("human", "human authors", "a human author", "<platform name, or human author>"):
            with self.subTest(value):
                self.assertTrue(pbc.check_body(GOOD.replace("Claude (Code / Web)", value), PLATFORMS, enforce_surfaces=True))
        two = GOOD.replace("- **Platform:** Claude (Code / Web)", "Platform: human author\nPlatform: Claude (Code / Web)")
        self.assertEqual(len(pbc.check_body(two, PLATFORMS, enforce_surfaces=True)), 1)
        self.assertEqual(len(pbc.check_body("Platform: human author\n", PLATFORMS, enforce_surfaces=True)), 4)


class RetiredLabelTests(unittest.TestCase):
    def test_codex_labels_rejected_with_required_form(self):
        for bad in ("Codex", "Codex (Multica)", "Codex (T3 Code)"):
            body = GOOD.replace("Claude (Code / Web)", bad)
            problems = pbc.check_body(body, PLATFORMS)
            self.assertEqual(len(problems), 1, bad)
            self.assertIn("ChatGPT (Codex / Work / Web)", problems[0])

    def test_required_form_and_other_platforms_pass(self):
        for ok in ("ChatGPT (Codex / Work / Web)", "Claude (Code / Web)"):
            self.assertEqual(pbc.check_body(GOOD.replace("Claude (Code / Web)", ok), PLATFORMS), [])

    def test_not_enforced_before_the_cutoff(self):
        body = GOOD.replace("Claude (Code / Web)", "Codex")
        self.assertEqual(pbc.check_body(body, PLATFORMS, enforce_retired=False), [])

    def test_retired_message_uses_canonical_name_and_strips_carriage_returns(self):
        body = GOOD.replace(
            "Claude (Code / Web)",
            "Codex (test\r::notice::INERT_WORKFLOW_CMD_MARKER)",
        )
        problems = pbc.check_body(body, PLATFORMS)
        self.assertEqual(len(problems), 1)
        self.assertIn("`Codex`", problems[0])
        self.assertIn("ChatGPT (Codex / Work / Web)", problems[0])
        self.assertNotIn("\r", problems[0])
        self.assertNotIn("::notice::", problems[0])
        self.assertNotIn("INERT_WORKFLOW_CMD_MARKER", problems[0])

    def test_crlf_body_passes(self):
        self.assertEqual(pbc.check_body(GOOD.replace("\n", "\r\n"), PLATFORMS), [])
        self.assertEqual(pbc.check_body(GOOD.replace("\n", "\r\n"), PLATFORMS, enforce_surfaces=True), [])


class WorkflowCommandEscapingTests(unittest.TestCase):
    def test_escapes_percent_before_cr_and_lf(self):
        raw = "100% done\r::notice::msg\nnext"
        self.assertEqual(pbc._escape_workflow_command(raw), "100%25 done%0D::notice::msg%0Anext")

    def test_platform_regexes_exclude_carriage_returns(self):
        text = "Platform: Codex (test\r::notice::INERT_WORKFLOW_CMD_MARKER)\n"
        self.assertEqual(pbc.PLATFORM_LINE.findall(text), [])
        self.assertEqual(pbc.PLATFORM_FIELD.findall(text), [])
        self.assertEqual(pbc.PLATFORM_LINE.findall("Platform: Codex\r\n"), ["Codex"])
        self.assertEqual(pbc.PLATFORM_FIELD.findall("Platform: Codex\r\n"), ["Codex"])


class EventTests(unittest.TestCase):
    def run_event(self, pr: dict) -> int:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "event.json"
            p.write_text(json.dumps({"pull_request": pr}), encoding="utf-8")
            agents = Path(d) / "AGENTS.md"
            rows = "".join(f"| {name} | role |\n" for name in PLATFORMS)
            agents.write_text(f"### Platforms\n| Platform | Role |\n| --- | --- |\n{rows}\n### Next\n", encoding="utf-8")
            old = os.environ.get("GITHUB_EVENT_PATH")
            os.environ["GITHUB_EVENT_PATH"] = str(p)
            old_argv = sys.argv
            sys.argv = ["pr_body_check.py", "--agents", str(agents)]
            try:
                return pbc.main()
            finally:
                sys.argv = old_argv
                if old is None:
                    os.environ.pop("GITHUB_EVENT_PATH")
                else:
                    os.environ["GITHUB_EVENT_PATH"] = old

    def test_bot_pr_is_exempt(self):
        self.assertEqual(self.run_event({"user": {"login": "dependabot[bot]", "type": "Bot"}, "body": ""}), 0)

    def test_old_codex_pr_passes_and_new_one_fails(self):
        body = GOOD.replace("Claude (Code / Web)", "Codex")
        user = {"login": "x", "type": "User"}
        self.assertEqual(self.run_event({"user": user, "body": body, "created_at": "2026-12-10T23:00:00Z"}), 0)
        self.assertEqual(self.run_event({"user": user, "body": body, "created_at": "2026-12-11T01:00:00Z"}), 1)

    def test_human_pr_with_bad_body_fails_and_good_body_passes(self):
        self.assertEqual(self.run_event({"user": {"login": "x", "type": "User"}, "body": "nothing"}), 1)
        self.assertEqual(self.run_event({"user": {"login": "x", "type": "User"}, "body": GOOD}), 0)

    def test_event_with_cr_workflow_command_injection_does_not_emit_raw_command(self):
        event_body = (
            "Platform: Codex (test\r::notice::INERT_WORKFLOW_CMD_MARKER)\n\n"
            "Self-re-review pass 1 completed.\n\n"
            "## Status\n- **Done:** test\n- **Not done and why:** none\n- **Next:** review\n"
        )
        for created_at in ("2026-12-15T00:00:00Z", "2026-12-20T00:00:00Z"):
            with self.subTest(created_at=created_at), tempfile.TemporaryDirectory() as d:
                event_path = Path(d) / "event.json"
                event_path.write_text(
                    json.dumps(
                        {
                            "pull_request": {
                                "user": {"login": "external-contributor", "type": "User"},
                                "created_at": created_at,
                                "body": event_body,
                            }
                        }
                    ),
                    encoding="utf-8",
                )
                stdout = io.StringIO()
                old = os.environ.get("GITHUB_EVENT_PATH")
                os.environ["GITHUB_EVENT_PATH"] = str(event_path)
                old_argv = sys.argv
                sys.argv = ["pr_body_check.py"]
                try:
                    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(io.StringIO()):
                        rc = pbc.main()
                finally:
                    sys.argv = old_argv
                    if old is None:
                        os.environ.pop("GITHUB_EVENT_PATH")
                    else:
                        os.environ["GITHUB_EVENT_PATH"] = old
                self.assertEqual(rc, 1)
                self.assertNotIn("\r", stdout.getvalue())
                self.assertNotIn("::notice::", stdout.getvalue())
                self.assertNotIn("INERT_WORKFLOW_CMD_MARKER", stdout.getvalue())

                proc = subprocess.run(
                    [sys.executable, str(SCRIPT)],
                    env={**os.environ, "GITHUB_EVENT_PATH": str(event_path)},
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 1)
                self.assertNotIn(b"\r", proc.stdout.replace(b"\r\n", b"\n"))
                self.assertNotIn(b"::notice::", proc.stdout)
                self.assertNotIn(b"INERT_WORKFLOW_CMD_MARKER", proc.stdout)


TYPES = ["chore", "ci", "docs", "feat", "fix", "refactor", "test"]


class BranchNameTests(unittest.TestCase):
    def test_reads_the_types_from_real_agents_md(self):
        self.assertEqual(pbc.branch_types((pbc.ROOT / "AGENTS.md").read_text(encoding="utf-8")), TYPES)

    def test_conforming_names_pass(self):
        for name in ("fix/142-print-margins", "ci/316-branch-name-check", "docs/296-platform-neutrality"):
            self.assertIsNone(pbc.check_branch(name, TYPES), name)

    def test_other_names_fail(self):
        for name in (
            "claude/awesome-darwin-9k33zb", "feature/142-x", "fix/print-margins", "fix/142", "fix/0-x",
            "fix/142-Print", "fix/142-print_margins", "fix/142-x/y", "fix/142-x\n", "",
        ):
            self.assertIsNotNone(pbc.check_branch(name, TYPES), repr(name))


class BranchEventTests(unittest.TestCase):
    def run_event(self, branch, created, user_type="User"):
        event = {"pull_request": {
            "body": GOOD.replace("Claude (Code / Web)", "ChatGPT (Work)"), "created_at": created,
            "head": {"ref": branch}, "user": {"type": user_type, "login": "someone"},
        }}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "event.json"
            path.write_text(json.dumps(event), encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(SCRIPT)],
                env={**os.environ, "GITHUB_EVENT_PATH": str(path)}, capture_output=True, text=True, check=False,
            )

    def test_new_pull_request_with_an_agent_session_branch_fails(self):
        result = self.run_event("claude/awesome-darwin-9k33zb", "2026-12-29T00:00:00Z")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("G01 5.5.2", result.stdout)

    def test_new_pull_request_with_a_conforming_branch_passes(self):
        result = self.run_event("ci/316-branch-name-check", "2026-12-29T00:00:00Z")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_earlier_pull_request_and_automation_are_not_checked(self):
        for branch, created, user_type in (
            ("claude/x", "2026-12-28T23:59:59Z", "User"), ("chore/sync-design-tokens", "2027-01-05T00:00:00Z", "Bot"),
        ):
            result = self.run_event(branch, created, user_type)
            self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
