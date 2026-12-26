"""Tests for scripts/verify.py: each rule must catch the defect it exists for."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "verify.py"
sys.path.insert(0, str(SCRIPT.parent))

import verify

SHA = "a" * 40
CI = (ROOT / verify.VERIFY).read_text(encoding="utf-8")
SHARED = f"""name: Shared
on:
  workflow_call:
permissions:
  contents: read
jobs:
  work:
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@{SHA} # v7
        with:
          persist-credentials: false
      - name: Text that looks like YAML
        run: |
          permissions: write-all
          echo "uses: actions/checkout@v7"
"""
CALLER = f"""on: push
permissions:
  contents: read
jobs:
  call:
    uses: owner/repo/.github/workflows/x.yml@{SHA} # v1
"""


class Workflows(unittest.TestCase):
    def problems(self, source, path=".github/workflows/shared.yml"):
        return "\n".join(verify.check_workflow(path, source))

    def edit(self, source, old, new):
        self.assertEqual(source.count(old), 1, old)
        return source.replace(old, new)

    def test_good_workflows_pass(self):
        for source in (SHARED, CALLER):
            self.assertEqual(self.problems(source), "")
        self.assertEqual(self.problems(CI, verify.VERIFY), "")

    def test_a_list_may_start_at_the_indent_of_its_key(self):
        for indent in ("", "  "):
            with self.subTest(indent):
                source = f"on:\n{indent}- push\n{indent}- pull_request\njobs: x\n"
                self.assertEqual(verify.read_yaml(source), {"on": ["push", "pull_request"], "jobs": "x"})

    def test_defects_in_any_workflow(self):
        top = "permissions:\n  contents: read\n"
        cases = [
            (top, "", "top-level permissions are missing"),
            (top, "permissions: write-all\n", "no more than contents: read"),
            (top, "permissions: read-all\n", "no more than contents: read"),
            (top, "permissions:\n  contents: write\n", "no more than contents: read"),
            (top, "permissions:\n  contents: read\n  issues: write\n", "no more than contents: read"),
            (top, "permissions: {contents: write}\n", "unsupported YAML"),
            ("    timeout-minutes: 5\n", "", "no timeout-minutes"),
            ("    timeout-minutes: 5\n", "    timeout-minutes: 5\n    permissions:\n      id-token: write\n",
             "job work: permissions"),
            (f"@{SHA} # v7", "@v7 # v7", "not pinned"),
            (f"@{SHA} # v7", f"@{SHA[:12]} # v7", "not pinned"),
            (f"@{SHA} # v7", f"@{SHA}", "no version comment"),
            (f"actions/checkout@{SHA} # v7", "docker://alpine:3", "not pinned"),
            (f"actions/checkout@{SHA} # v7", "./local-action", "not pinned"),
            ("          persist-credentials: false\n", "          fetch-depth: 0\n", "persist-credentials"),
            ("  workflow_call:", "  pull_request_target:", "pull_request_target is not allowed"),
            ("on:\n  workflow_call:", "on: [push, workflow_run]", "workflow_run is not allowed"),
            ("echo \"uses", "echo ${{ secrets.TOKEN }} \"uses", "must not use secrets"),
            ("  work:\n", "  work: &anchor\n", "unsupported YAML"),
            ("  work:\n", "  work:\n    timeout-minutes: 5\n", "duplicate key"),
        ]
        for old, new, expected in cases:
            with self.subTest(expected, new=new):
                self.assertIn(expected, self.problems(self.edit(SHARED, old, new)))

    def test_called_workflow_must_be_pinned_and_get_no_secrets(self):
        self.assertIn("not pinned", self.problems(self.edit(CALLER, f"@{SHA}", "@main")))
        self.assertIn("must not use secrets", self.problems(CALLER + "    secrets: inherit\n"))

    def test_verify_job_cannot_be_skipped(self):
        cases = [
            ("  pull_request:\n", "", "trigger pull_request is missing"),
            ("  workflow_dispatch:\n", "", "trigger workflow_dispatch is missing"),
            ("  pull_request:\n", "  pull_request:\n    paths:\n      - scripts/**\n", "must not filter paths"),
            ("    branches: [main]\n", "    branches: [main]\n    paths-ignore: [docs]\n", "must not filter paths"),
            ("  pull_request:\n", "  pull_request:\n    types: [closed]\n", "must have no filters"),
            ("  verify:\n", "  verify:\n    name: Other\n", "must not set name"),
            ("  verify:\n", "  verify:\n    if: false\n", "must not set if"),
            ("  verify:\n", "  verify:\n    needs: other\n", "must not set needs"),
            ("        run: python3 scripts/verify.py\n",
             "        continue-on-error: true\n        run: python3 scripts/verify.py\n", "must not skip"),
            ("run: python3 scripts/verify.py\n", "run: python3 scripts/verify.py || true\n",
             "must run python3 scripts/verify.py"),
            ("run: python3 -m ruff check\n", "run: python3 -m ruff check --exit-zero\n", "must run python3 -m ruff"),
            ("run: python3 -m mypy\n", "run: echo types\n", "must run python3 -m mypy"),
            ("--require-hashes -r scripts/requirements.txt", "-r scripts/requirements.txt", "only from the lockfiles"),
            ("--require-hashes -r scripts/requirements-pip.txt", "pip==26.3.1", "must run python3 -m pip install"),
            ("run: python3 -m unittest discover -s tests\n", "run: echo tests\n", "must run python3 -m unittest"),
        ]
        for old, new, expected in cases:
            with self.subTest(expected, new=new):
                self.assertIn(expected, self.problems(self.edit(CI, old, new), verify.VERIFY))


class Rules(unittest.TestCase):
    AGENTS = "### R2 paths (mirrored)\n" + "".join(f"- `{p}`\n" for p in sorted(verify.REQUIRED_R2)) + "\n### Next\n"
    OWNERS = "# note\n" + "".join(f"/{p} {verify.OWNER}\n" for p in sorted(verify.REQUIRED_R2))

    def test_length_limits(self):
        self.assertEqual(verify.check_agents("x\n" * 150), [])
        self.assertIn("150 lines", verify.check_agents("x\n" * 151)[0])
        self.assertEqual(verify.check_agents("x" * 24_000), [])
        self.assertIn("24,000 characters", verify.check_agents("x" * 24_001)[0])

    def test_session_rule_states_the_window_and_the_checkpoint(self):
        good = "- **Sessions (`G01 §5.10`):** Use the full context window. Stop at `90%`.\n"
        self.assertEqual(verify.check_session_rule(good), [])
        for text, count in ((good.replace("full context", "context"), 1), (good.replace("`90%`", "a limit"), 1),
                            ("# Rules\n", 2), (f"<!--\n{good}-->\n", 2), (good.replace("Sessions", "Other"), 2)):
            with self.subTest(text):
                self.assertEqual(len(verify.check_session_rule(text)), count)

    def test_owners_mirror_the_r2_paths(self):
        self.assertEqual(verify.check_owners(self.AGENTS, self.OWNERS), [])
        cases = [
            (self.AGENTS, self.OWNERS.replace(f"/scripts/ {verify.OWNER}\n", ""), "CODEOWNERS: R2 path scripts/"),
            (self.AGENTS.replace("- `scripts/`\n", ""), self.OWNERS, "AGENTS.md: R2 path scripts/"),
            (self.AGENTS.replace("- `scripts/`\n", ""), self.OWNERS.replace(f"/scripts/ {verify.OWNER}\n", ""),
             "R2 path scripts/"),
            (self.AGENTS, self.OWNERS + f"/extra/ {verify.OWNER}\n", "AGENTS.md: R2 path extra/"),
            (self.AGENTS, self.OWNERS + "/scripts/\n", "owned only by"),
            (self.AGENTS, self.OWNERS + f"* {verify.OWNER}\n", "owned only by"),
        ]
        for agents, owners, expected in cases:
            with self.subTest(expected):
                self.assertIn(expected, "\n".join(verify.check_owners(agents, owners)))


class Tools(unittest.TestCase):
    PIN = "ruff==1.2.3 \\\n    --hash=sha256:" + "a" * 64

    def test_requirements_need_an_exact_version_and_a_hash(self):
        good = [self.PIN + "\n", f"# note\n{self.PIN} \\\n    --hash=sha256:{'b' * 64}\n\n# note\n{self.PIN}\n"]
        bad = ["", "# only a note\n", "ruff==1.2.3\n", "ruff\n", self.PIN.replace("==", ">="), self.PIN.replace("1.2.3", "1.*"),
               self.PIN + "\nmypy==1.0\n", self.PIN[:-1], "--index-url https://example.com\n" + self.PIN]
        for text in good:
            with self.subTest(text):
                self.assertEqual(verify.check_lockfile("x.txt", text), [])
        for text in bad:
            with self.subTest(text):
                self.assertEqual(len(verify.check_lockfile("x.txt", text)), 1)

    def test_the_tool_settings_are_an_r2_path(self):
        self.assertIn("pyproject.toml", verify.REQUIRED_R2)

    def test_lockfiles_of_other_package_managers(self):
        self.assertEqual(verify.check_other_lockfiles({"scripts/requirements.txt", "a.lock"}), [])
        self.assertEqual(len(verify.check_other_lockfiles({"uv.lock", "scripts/poetry.lock"})), 2)


class Links(unittest.TestCase):
    def problems(self, text):
        with tempfile.TemporaryDirectory(prefix="hub links ") as folder:
            root = Path(folder).resolve()
            (root / "docs").mkdir()
            (root / "docs" / "a.md").write_text(text, encoding="utf-8")
            (root / "b.md").write_text("# Upgrade or `roll` back\n\n## Same\n\n## Same\n", encoding="utf-8")
            return verify.check_links("docs/a.md", text, root, {"docs/a.md", "b.md"})

    def test_links(self):
        good = ["[x](../b.md)", "[`x`](/b.md)", "[x](../b.md#upgrade-or-roll-back)", "[x](../b.md#same-1)",
                "# Here\n[x](#here)", "[x](https://example.com/none.md)", "[x](../docs)",
                "`[x](none.md)`", "```md\n[x](none.md)\n```", "[x][y]\n\n[y]: ../b.md"]
        bad = ["[x](none.md)", "[x](../b.md#none)", "[x](../../outside.md)", "[x][y]\n\n[y]: none.md", "[x](#none)"]
        for text in good:
            with self.subTest(text):
                self.assertEqual(self.problems(text), [])
        for text in bad:
            with self.subTest(text):
                self.assertEqual(len(self.problems(text)), 1)


class DocChecks(unittest.TestCase):
    TRACKED = frozenset({"AGENTS.md", ".github/workflows/ci.yml", "docs/adr/README.md", "docs/adr/0001-a.md",
                         "tests/test_a.py"})

    def test_quoted_paths(self):
        good = ["`AGENTS.md`", "`@AGENTS.md`", "`ci.yml`", "`docs/adr/`", "`docs/adr`", "`tests/test_*.py`", "`./AGENTS.md`",
                "`python3 tests/test_a.py && git -C x`", "`N/A`", "`<type>/<slug>`", "`ubuntu-24.04`", "`risk:R0`",
                "none.md", "```sh\nnone/none.md\n```", "[`08_Tools/x.json`](https://example.com/x.json)"]
        bad = ["`none.md`", "`@none.md`", "`docs/none.md`", "`docs/none/`", "`tests/none_*.py`", "`python3 scripts/none.py`",
               "`ocs/adr/`", "`docs/ad`", "[`docs/none.md`](AGENTS.md)", "``docs/none.md``"]
        for text in good:
            with self.subTest(text):
                self.assertEqual(verify.check_quoted_paths("AGENTS.md", text, self.TRACKED), [])
        for text in bad:
            with self.subTest(text):
                self.assertEqual(len(verify.check_quoted_paths("AGENTS.md", text, self.TRACKED)), 1)

    def test_own_sections(self):
        head = "# Rules\n\n## 1. First\n\n### 1.2 Detail\n\n"
        good = ["see §1", "see §1.2", "(§1)", "`AGENTS.md` §1", "`G01 §9`", "G01 §9.1", "`G01 §5.8`–`§9.9`", "`PUB-05` §9"]
        bad = ["see §2", "see §1.3", "(§2)", "`AGENTS.md` §2", "`AGENTS.md §2`", "the paths in §2, and `G01 §1`"]
        for text in good:
            with self.subTest(text):
                self.assertEqual(verify.check_sections(head + text), [])
        for text in bad:
            with self.subTest(text):
                self.assertEqual(len(verify.check_sections(head + text)), 1)

    def test_adr_index_lists_every_record(self):
        self.assertEqual(verify.check_adr_index("[a](0001-a.md)", self.TRACKED), [])
        self.assertIn("0001-a.md is not listed", verify.check_adr_index("0001-a.md", self.TRACKED)[0])

    def test_shims_only_import(self):
        self.assertEqual(verify.check_shim("CLAUDE.md", "@AGENTS.md\n\nRead [AGENTS.md](AGENTS.md).\n"), [])
        for text in ("", "# Rules\n@AGENTS.md\n", "`@AGENTS.md`\n", "@AGENTS.md\n\nRead it.\n\nNever push.\n"):
            with self.subTest(text):
                self.assertEqual(len(verify.check_shim("CLAUDE.md", text)), 1)

    def test_skill_copies_match(self):
        source, copy = ".agents/skills/a/SKILL.md", ".claude/skills/a/SKILL.md"
        for files, count in (({}, 0), ({source: b"1", copy: b"1"}, 0), ({source: b"1", copy: b"2"}, 1),
                             ({source: b"1"}, 1), ({copy: b"1"}, 1)):
            with self.subTest(files):
                self.assertEqual(len(verify.check_skills(set(files), files.get)), count)

    def test_the_session_rule_check_runs_on_the_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            root, tracked = Path(folder), verify.tracked_files(ROOT)
            for name in tracked:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes((ROOT / name).read_bytes())
            rules = (root / "AGENTS.md").read_text(encoding="utf-8")
            (root / "AGENTS.md").write_text(rules.replace("`90%`", "most"), encoding="utf-8")
            self.assertEqual(verify.verify(root, tracked), ["AGENTS.md: the session rule does not mention `90%`"])

    def test_each_check_runs_on_the_repository(self):
        tracked = verify.tracked_files(ROOT)
        cases = [("AGENTS.md", "\n`docs/none.md`\n", "quoted path docs/none.md"), ("AGENTS.md", "\nSee §99.\n", "§99"),
                 ("GEMINI.md", "\nNever push.\n", "GEMINI.md: must only import"),
                 ("CLAUDE.md", "\n`none.md`\n", "quoted path none.md"),
                 ("docs/adr/9999-new.md", "# New\n", "9999-new.md is not listed"),
                 (".agents/skills/a/SKILL.md", "# A\n", "differs from its source"),
                 ("scripts/requirements.txt", "black\n", "black needs an exact version"),
                 ("uv.lock", "", "another package manager")]
        for path, text, expected in cases:
            with self.subTest(expected), tempfile.TemporaryDirectory(prefix="hub docs ") as folder:
                root = Path(folder)
                for name in tracked:
                    (root / name).parent.mkdir(parents=True, exist_ok=True)
                    (root / name).write_bytes((ROOT / name).read_bytes())
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                with (root / path).open("a", encoding="utf-8") as file:
                    file.write(text)
                self.assertIn(expected, "\n".join(verify.verify(root, tracked | {path})))


class CommandLine(unittest.TestCase):
    def run_copy(self, prepare):
        """Run a copy of the script in a new repository, from another folder."""
        with tempfile.TemporaryDirectory(prefix="hub verify ") as folder:
            root = Path(folder)
            (root / "scripts").mkdir()
            (root / "scripts" / "verify.py").write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
            prepare(root)
            return subprocess.run([sys.executable, str(root / "scripts" / "verify.py")],
                                  check=False, capture_output=True, text=True, cwd=tempfile.gettempdir())

    def test_this_repository_passes(self):
        self.assertEqual(verify.verify(ROOT, verify.tracked_files(ROOT)), [])

    def test_problems_exit_1(self):
        result = self.run_copy(lambda root: subprocess.run(["git", "init", "-q", str(root)], check=True))
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("AGENTS.md: missing", result.stdout)

    def test_without_git_it_stops_and_reports_no_pass(self):
        with tempfile.TemporaryDirectory(prefix="hub empty bin ") as empty:
            result = subprocess.run([sys.executable, str(SCRIPT)], check=False, capture_output=True, text=True,
                                    cwd=tempfile.gettempdir(), env={**os.environ, "PATH": empty})
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertRegex(result.stderr, "could not run.*'git'")

    def test_failure_to_run_exits_2(self):
        result = self.run_copy(lambda root: None)
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("could not run", result.stderr)


if __name__ == "__main__":
    unittest.main()
