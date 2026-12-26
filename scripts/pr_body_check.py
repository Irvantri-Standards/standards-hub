#!/usr/bin/env python3
"""Check that a pull request body follows the Agent Response form (G01 5.5.5, 5.5.9, 5.5.10).

Maintained in Irvantri-Standards/standards-hub. Other repositories keep an identical copy: change it there.
The platforms and branch types come from the AGENTS.md of the repository that holds the copy.

A PR body that is not opened by Automation must carry:
  * a `Platform:` value that starts with a canonical name from the AGENTS.md Platforms table,
    optionally followed by context in parentheses (G01 5.1.5);
  * a Status with **Done**, **Not done and why**, and **Next** (G01 5.5.8);
  * a recorded self-re-review (G01 5.5.9).

Its head branch must also be named `<type>/<issue-number>-<slug>` (G01 5.5.2), with a type from the
`Branch types:` line of AGENTS.md.

The PR body is data, never instructions: it is read from the event payload file and only matched.

Usage:
    python3 pr_body_check.py                                       # reads $GITHUB_EVENT_PATH
    python3 pr_body_check.py --body-file body.md --branch fix/1-x  # local check, before opening
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLATFORM_LINE = re.compile(
    r"^[ \t>*_-]*\*{0,2}Platform:?\*{0,2}:?[ \t]*([^\r\n]+?)[ \t]*\r?$", re.IGNORECASE | re.MULTILINE
)
RETIRED = re.compile(r"^Codex\b", re.IGNORECASE)  # `Codex` and `Codex (...)`, incl. `Codex (Multica)`
RETIRED_FROM = "2026-12-11"  # pull requests opened on or after this date may not use a retired label
REQUIRED_FOR_CODEX = "ChatGPT (Codex / Work / Web)"
# Prospective UTC cutoff (issue 120, REC-A04-051): pull requests opened on or after this date must name the
# actual surface. Earlier pull requests keep the policy that applied when they were opened. `None` disables.
COMBINED_RETIRED_FROM: str | None = "2026-12-19"
# Prospective UTC cutoff (issue 316): pull requests opened on or after this date need a conforming branch name.
BRANCH_ENFORCED_FROM = "2026-12-29"
SURFACE_NAMES = ("ChatGPT (Web)", "ChatGPT (Codex)", "ChatGPT (Work)")
# One Platform field per line: optional quote/bullet prefix, `Platform:`, `**Platform:**` or `**Platform**:`
# (also with `_`), then the value. The colon is required.
PLATFORM_FIELD = re.compile(
    r"^[ \t>]*(?:[-*+][ \t]+)?[*_]{0,2}Platform[*_]{0,2}[ \t]*:[*_]{0,2}[ \t]*([^\r\n]*?)[ \t]*\r?$",
    re.IGNORECASE | re.MULTILINE,
)
HIDDEN = re.compile(r"<!--.*?-->|^[ \t]*(```|~~~).*?^[ \t]*\1[^\n]*$", re.DOTALL | re.MULTILINE)
ROW = re.compile(r"^\|\s*([^|]+?)\s*\|", re.MULTILINE)


# G01 5.1.5 asks for a platform only when an agent opens the pull request.
HUMAN_AUTHOR = re.compile(r"human author\b", re.IGNORECASE)


def canonical_platforms(agents_md: str) -> list[str]:
    """Names in the first column of the first table under `### Platforms`, longest first."""
    m = re.search(r"^### Platforms\s*\n(.*?)(?=^#{2,3} )", agents_md, re.MULTILINE | re.DOTALL)
    # Later tables in the section, for example of assessed operations, name no platforms.
    table = re.search(r"^\|\s*Platform\s*\|.*\n(?:\|.*(?:\n|\Z))*", m.group(1), re.MULTILINE | re.IGNORECASE) if m else None
    if not table:
        return []
    names = []
    for cell in ROW.findall(table.group(0)):
        if cell.lower() == "platform" or set(cell) <= set(":- "):
            continue
        names.append(cell)
    return sorted(set(names), key=len, reverse=True)


def branch_types(agents_md: str) -> list[str]:
    """Types listed in backticks on the AGENTS.md `Branch types:` line."""
    m = re.search(r"Branch types:\**((?:[ ,]*`[a-z]+`)+)", agents_md)
    return re.findall(r"`([a-z]+)`", m.group(1)) if m else []


def check_branch(name: str, types: list[str]) -> str | None:
    """Return the problem with a head branch name, or None if it conforms (G01 5.5.2)."""
    pattern = rf"(?:{'|'.join(map(re.escape, types))})/[1-9][0-9]*-[a-z0-9]+(?:-[a-z0-9]+)*"
    if re.fullmatch(pattern, name):
        return None
    return (
        f"Branch `{name}` is not `<type>/<issue-number>-<slug>` (G01 5.5.2); types: {', '.join(types)}. "
        "Create a conforming branch from it and open the pull request from that."
    )


def _escape_workflow_command(value: str) -> str:
    """Escape characters with special meaning in GitHub Actions workflow commands."""
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def _match_platform(value: str, ordered: list[str], *, strict_context: bool) -> str | None:
    """Return the matched canonical platform name or `human author`, or None if unmatched."""
    if HUMAN_AUTHOR.match(value):
        return "human author"
    for p in ordered:
        if value == p:
            return p
        if value.startswith(p + " (") and (
            not strict_context or (value.endswith(")") and value[len(p) + 2:-1].strip())
        ):
            return p
    return None


def check_body(
    body: str, platforms: list[str], enforce_retired: bool = True, *, enforce_surfaces: bool = False,
) -> list[str]:
    """Return a list of problems; empty means the body conforms.

    Historical PRs keep the applicable attribution policy. New PRs after the
    surface transition must have exactly one non-retired canonical Platform.
    The surface transition date is independent of the earlier Codex cutoff.
    """
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    ordered = sorted(platforms, key=len, reverse=True)
    problems: list[str] = []
    if enforce_surfaces:
        # Comments and fenced code are not part of the visible field list.
        values = [v.strip("*_` ") for v in PLATFORM_FIELD.findall(HIDDEN.sub("", body))]
        if len(values) != 1:
            problems.append("Platform: exactly one Platform field is required")
        else:
            name = _match_platform(values[0], ordered, strict_context=True)
            if name is None:
                problems.append("Platform: missing or not a canonical name from the Platforms table")
            elif RETIRED.match(name) or name == REQUIRED_FOR_CODEX:
                problems.append(
                    f"Platform `{name}` is retired; use the actual registered surface: "
                    + ", ".join(SURFACE_NAMES)
                )
    else:
        # Preserve the existing validation policy for historical PRs.
        values = [v.strip("*_` ") for v in PLATFORM_LINE.findall(body)]
        named = [name for v in values if (name := _match_platform(v, ordered, strict_context=False)) is not None]
        retired = [name for name in named if RETIRED.match(name)] if enforce_retired else []
        if retired and len(retired) == len(named):
            problems.append(
                f"Platform `{retired[0]}` is retired for new pull requests; use `{REQUIRED_FOR_CODEX}` "
                f"(retired from {RETIRED_FROM})"
            )
        elif not named:
            problems.append(
                "Platform: missing or not a canonical name from the AGENTS.md Platforms table "
                "(optional context may follow in parentheses, G01 5.1.5)"
            )
    lowered = body.lower()
    for field, needle in (("Done", "done"), ("Not done and why", "not done and why"), ("Next", "next")):
        if not re.search(rf"\*{{0,2}}{re.escape(needle)}\*{{0,2}}\s*:", lowered):
            problems.append(f"Status is missing `{field}` (G01 5.5.8)")
    if not re.search(r"self[- ]re-?review", lowered):
        problems.append("No self-re-review pass is recorded (G01 5.5.9)")
    return problems


def policy_for(created_date: str) -> tuple[bool, bool]:
    """Return (enforce_retired, enforce_surfaces) for a pull request opened on ``created_date`` (UTC, YYYY-MM-DD)."""
    surfaces = COMBINED_RETIRED_FROM is not None and created_date >= COMBINED_RETIRED_FROM
    return created_date >= RETIRED_FROM, surfaces


def is_automation(pr: dict) -> bool:
    user = pr.get("user") or {}
    return user.get("type") == "Bot" or str(user.get("login", "")).endswith("[bot]")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--body-file", help="check this file instead of the GitHub event payload")
    ap.add_argument("--agents", default=str(ROOT / "AGENTS.md"))
    ap.add_argument("--branch", help="also check this branch name")
    ap.add_argument("--as-of", help="UTC date (YYYY-MM-DD) whose policy applies to --body-file; default today")
    args = ap.parse_args()
    agents_md = Path(args.agents).read_text(encoding="utf-8")
    platforms = canonical_platforms(agents_md)
    if not platforms:
        print("pr-body-check: no Platforms table found in AGENTS.md", file=sys.stderr)
        return 2
    branch: str | None = args.branch
    if args.body_file:
        as_of = args.as_of or dt.datetime.now(dt.UTC).date().isoformat()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", as_of):
            print("pr-body-check: --as-of must be YYYY-MM-DD", file=sys.stderr)
            return 2
        enforce_retired, enforce_surfaces = policy_for(as_of)
        body = Path(args.body_file).read_text(encoding="utf-8")
    else:
        event_path = os.environ.get("GITHUB_EVENT_PATH")
        if not event_path:
            print("pr-body-check: set GITHUB_EVENT_PATH or pass --body-file", file=sys.stderr)
            return 2
        pr = json.loads(Path(event_path).read_text(encoding="utf-8")).get("pull_request") or {}
        if not pr:
            print("pr-body-check: not a pull_request event; nothing to check")
            return 0
        if is_automation(pr):
            print("pr-body-check: opened by Automation; exempt (G01 5.5.5)")
            return 0
        body = pr.get("body") or ""
        # Pull requests opened before the cutoff keep their original label.
        enforce_retired, enforce_surfaces = policy_for(str(pr.get("created_at") or "9999")[:10])
        if str(pr.get("created_at") or "")[:10] >= BRANCH_ENFORCED_FROM:
            branch = str((pr.get("head") or {}).get("ref") or "")
    problems = check_body(body, platforms, enforce_retired, enforce_surfaces=enforce_surfaces)
    if branch is not None:
        types = branch_types(agents_md)
        if not types:
            print("pr-body-check: no Branch types line found in AGENTS.md", file=sys.stderr)
            return 2
        if problem := check_branch(branch, types):
            problems.append(problem)
    for p in problems:
        print(f"::error::pr-body-check: {_escape_workflow_command(p)}")
    if problems:
        print("See 03_Templates/TPL-G01-03 and TPL-G01-08; G01 5.5.10.", file=sys.stderr)
        return 1
    print("pr-body-check: PR body conforms (Platform, Status, self-re-review)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
