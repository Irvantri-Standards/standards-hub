"""Tests for the ChatGPT surface-name transition in scripts/pr_body_check.py (REC-A04-051 in standards-design)."""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pr_body_check as pbc

PLATFORMS = ["Claude (Code / Web)", "Codex", "Codex (Multica)",
             "ChatGPT (Codex / Work / Web)", *pbc.SURFACE_NAMES]
STATUS = "\nSelf-re-review: diff checked.\nDone: x\nNot done and why: none\nNext: review\n"
USER = {"login": "x", "type": "User"}


class SurfaceTransitionTests(unittest.TestCase):
    def check(self, fields: str, *, new: bool = True, legacy: bool = True) -> list[str]:
        return pbc.check_body(fields + STATUS, PLATFORMS, legacy, enforce_surfaces=new)

    def test_surface_labels_and_field_forms(self):
        forms = ("Platform: {}", "- **Platform:** {}", "**Platform**: {}", "> Platform: {}",
                 "* _Platform:_ {}", "  platform: {}", "Platform: {} (Sonnet 5.5)")
        for name in (*pbc.SURFACE_NAMES, "Claude (Code / Web)"):
            for form in forms:
                with self.subTest(name=name, form=form):
                    self.assertEqual(self.check(form.format(name)), [])

    def test_retired_labels_rejected_with_or_without_context(self):
        for name in ("Codex", "Codex (Multica)", "Codex (custom)", pbc.REQUIRED_FOR_CODEX,
                     pbc.REQUIRED_FOR_CODEX + " (Web)", pbc.REQUIRED_FOR_CODEX + " (ChatGPT (Web))"):
            with self.subTest(name=name):
                problems = self.check(f"Platform: {name}")
                self.assertEqual(len(problems), 1)
                self.assertIn("retired", problems[0])

    def test_duplicate_empty_and_missing_fields(self):
        for fields in ("Platform: ChatGPT (Web)\nPlatform: ChatGPT (Web)",
                       "Platform: Codex\nPlatform: ChatGPT (Web)",
                       "Platform: unknown\nPlatform: ChatGPT (Web)",
                       "Platform: \nPlatform: ChatGPT (Web)", "Platform: ", "", "Platform ChatGPT (Web)"):
            with self.subTest(fields=fields):
                self.assertTrue(self.check(fields))

    def test_malformed_context(self):
        for name in ("ChatGPT", "ChatGPT (Web) suffix", "ChatGPT (Web) (", "ChatGPT (Web) ()",
                     "ChatGPT (Web)x", "ChatGPT(Web)"):
            with self.subTest(name=name):
                self.assertTrue(self.check(f"Platform: {name}"))

    def test_comments_and_code_fences_are_not_fields(self):
        ok = "Platform: ChatGPT (Web)"
        for hidden in ("<!-- Platform: Codex -->", "<!--\nPlatform: ChatGPT (Web)\n-->",
                       "```\nPlatform: Codex\n```", "~~~text\nPlatform: ChatGPT (Web)\n~~~"):
            with self.subTest(hidden=hidden):
                self.assertEqual(self.check(f"{hidden}\n{ok}"), [])
        # A field that exists only inside hidden text does not count.
        self.assertTrue(self.check("<!-- Platform: ChatGPT (Web) -->"))

    def test_other_status_checks_still_apply_after_transition(self):
        problems = pbc.check_body("Platform: ChatGPT (Web)\n", PLATFORMS, True, enforce_surfaces=True)
        self.assertEqual(len(problems), 4)

    def test_historical_policy_is_unchanged(self):
        self.assertEqual(self.check("Platform: Codex", new=False, legacy=False), [])
        self.assertTrue(self.check("Platform: Codex", new=False))
        self.assertEqual(self.check(f"Platform: {pbc.REQUIRED_FOR_CODEX}", new=False), [])
        # Surface names are accepted before the cutoff once they are in the table.
        self.assertEqual(self.check("Platform: ChatGPT (Web)", new=False), [])
        # Historical duplicate fields keep their old tolerance.
        self.assertEqual(self.check("Platform: Claude (Code / Web)\nPlatform: unknown", new=False), [])


class PolicyDateTests(unittest.TestCase):
    def test_cutoff_is_set_and_independent_of_the_codex_cutoff(self):
        self.assertEqual(pbc.RETIRED_FROM, "2026-12-11")
        cutoff = pbc.COMBINED_RETIRED_FROM or ""
        self.assertRegex(cutoff, r"^\d{4}-\d{2}-\d{2}$")
        self.assertGreater(cutoff, pbc.RETIRED_FROM)

    def test_policy_for_boundaries(self):
        with patch.object(pbc, "COMBINED_RETIRED_FROM", "2026-12-20"):
            self.assertEqual(pbc.policy_for("2026-12-10"), (False, False))
            self.assertEqual(pbc.policy_for("2026-12-11"), (True, False))
            self.assertEqual(pbc.policy_for("2026-12-19"), (True, False))
            self.assertEqual(pbc.policy_for("2026-12-20"), (True, True))
            self.assertEqual(pbc.policy_for("9999"), (True, True))
        with patch.object(pbc, "COMBINED_RETIRED_FROM", None):
            self.assertEqual(pbc.policy_for("2099-01-01"), (True, False))


class MainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.agents = self.root / "AGENTS.md"
        self.agents.write_text("### Platforms\n| Platform | Role |\n" +
                               "\n".join(f"| {x} | role |" for x in PLATFORMS) + "\n### Next\n")

    def run_main(self, argv: list[str], env: dict[str, str] | None = None) -> int:
        with patch.object(pbc, "COMBINED_RETIRED_FROM", "2026-12-20"), \
             patch.object(sys, "argv", ["pr_body_check.py", "--agents", str(self.agents), *argv]), \
             patch.dict(os.environ, env or {}), \
             contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return pbc.main()

    def event(self, date: str, platform: str, bot: bool = False) -> int:
        path = self.root / "event.json"
        path.write_text(json.dumps({"pull_request": {
            "user": {"login": "x", "type": "Bot" if bot else "User"},
            "body": f"Platform: {platform}" + STATUS, "created_at": date}}))
        return self.run_main([], {"GITHUB_EVENT_PATH": str(path)})

    def test_event_cutoffs_and_bot_exemption(self):
        self.assertEqual(self.event("2026-12-10T23:59:59Z", "Codex"), 0)
        self.assertEqual(self.event("2026-12-11T00:00:00Z", "Codex"), 1)
        self.assertEqual(self.event("2026-12-19T23:59:59Z", pbc.REQUIRED_FOR_CODEX), 0)
        self.assertEqual(self.event("2026-12-20T00:00:00Z", pbc.REQUIRED_FOR_CODEX), 1)
        self.assertEqual(self.event("2026-12-20T00:00:00Z", "ChatGPT (Web)"), 0)
        self.assertEqual(self.event("2026-12-20T00:00:00Z", "unknown", bot=True), 0)

    def test_body_file_uses_as_of_date(self):
        body = self.root / "body.md"
        body.write_text(f"Platform: {pbc.REQUIRED_FOR_CODEX}" + STATUS)
        self.assertEqual(self.run_main(["--body-file", str(body), "--as-of", "2026-12-19"]), 0)
        self.assertEqual(self.run_main(["--body-file", str(body), "--as-of", "2026-12-20"]), 1)
        self.assertEqual(self.run_main(["--body-file", str(body), "--as-of", "20261220"]), 2)


if __name__ == "__main__":
    unittest.main()
