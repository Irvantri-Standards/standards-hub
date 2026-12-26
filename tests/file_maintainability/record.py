"""Record or re-check what today's three file-size checkers answer on the fixture repository.

    python3 tests/file_maintainability/record.py --design DIR --array-framework DIR --pageworks DIR [--check]

Each DIR is a checkout that still has its own checker. The recorded answers come only from those
checkers, never from the shared checker that will be tested against them.
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fixture_repo import build, sibling

HERE = Path(__file__).resolve().parent
RECORDED = HERE / "recorded.json"
TOOL_DIR = {"design": "08_Tools", "array-framework": "scripts", "pageworks": "scripts"}


def cases(commits, base):
    """Name -> (arguments, start directory relative to the checkout, or absolute)."""
    span = lambda first, last: ["--base", commits[first], "--head", commits[last]]
    return {
        "range: every change": (span("before", "after"), "."),
        "range: from a nested directory": (span("before", "after"), "src/components"),
        "range: diverged branches use the merge base": (span("main", "side"), "."),
        "range: head defaults to HEAD": (["--base", commits["after"]], "."),
        "range: no changes": (span("after", "after"), "."),
        "range: unknown base": (["--base", "0" * 40], "."),
        "range: unknown head": (["--base", commits["before"], "--head", "missing"], "."),
        "range: no merge base": (span("unrelated", "main"), "."),
        "inventory: top level": (["--inventory"], "."),
        "inventory: nested directory": (["--inventory"], "src/components"),
        "inventory: outside any repository": (["--inventory"], base / "outside"),
        "inventory: inside a sibling checkout": (["--inventory"], base / "sibling checkout"),
        "policy: missing": (["--inventory", "--policy", str(base / "no-policy.json")], "."),
        "policy: not JSON": (["--inventory", "--policy", str(base / "not-json.json")], "."),
        "policy: no keys": (["--inventory", "--policy", str(base / "no-keys.json")], "."),
        "runtime: git missing": (["--inventory"], "."),
    }


def answers(checker, policy, tool_dir, errors=None):
    """Run one checker, placed in the fixture checkout as its repository places it.

    `errors`, if given, receives each case's standard error.
    """
    with tempfile.TemporaryDirectory(prefix="file size ") as tmp:
        base = Path(tmp).resolve()
        repo = base / "fixture checkout"
        commits = build(repo)
        sibling(base / "sibling checkout")
        (base / "outside").mkdir()
        (base / "empty bin").mkdir()
        (base / "not-json.json").write_text("{", encoding="utf-8")
        (base / "no-keys.json").write_text("{}", encoding="utf-8")
        script = repo / tool_dir / "file_maintainability.py"
        script.parent.mkdir(exist_ok=True)
        # Untracked, so the checker does not report itself.
        shutil.copyfile(checker, script)
        shutil.copyfile(policy, script.with_name("file-maintainability.json"))
        found = {}
        for name, (args, start) in cases(commits, base).items():
            env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(base)}
            if name == "runtime: git missing":
                env["PATH"] = str(base / "empty bin")
            done = subprocess.run([sys.executable, str(script), *args], cwd=repo / start, env=env,
                                  capture_output=True, text=True, check=False)
            if errors is not None:
                errors[name] = done.stderr
            found[name] = {"exit": done.returncode,
                           "findings": json.loads(done.stdout) if done.stdout else None,
                           "traceback": "Traceback" in done.stderr}
        # The inventory reads the working tree: a local edit counts and a locally deleted file does not.
        (repo / "seed.md").write_bytes(b"x" * 60000)
        (repo / "bytes" / "100001.txt").unlink()
        done = subprocess.run([sys.executable, str(script), "--inventory"], cwd=repo,
                              capture_output=True, text=True, check=True)
        found["inventory: uncommitted changes"] = {"exit": 0, "findings": json.loads(done.stdout), "traceback": False}
        return commits, found


def share_repeats(found):
    """Replace an answer that repeats an earlier case with that case's name."""
    kept: dict[str, dict] = {}
    for name, answer in found.items():
        first = next((other for other, value in kept.items() if value == answer), None)
        kept[name] = {"same as": first} if first else answer
    return kept


def dump(record):
    """JSON with one finding per line, so that a change is easy to review."""
    marks = []

    def compact(value):
        if isinstance(value, dict):
            if "severity" in value:
                marks.append(json.dumps(value, sort_keys=True, ensure_ascii=False))
                return f"@{len(marks) - 1}@"
            return {key: compact(item) for key, item in value.items()}
        return [compact(item) for item in value] if isinstance(value, list) else value

    text = json.dumps(compact(record), indent=1, sort_keys=True, ensure_ascii=False)
    for index, line in enumerate(marks):
        text = text.replace(f'"@{index}@"', line)
    return text + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in TOOL_DIR:
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--check", action="store_true", help="compare with recorded.json instead of writing it")
    args = parser.parse_args()
    record: dict[str, dict] = {"sources": {}, "answers": {}}
    checkers = {name: getattr(args, name.replace("-", "_")) / tool_dir / "file_maintainability.py"
                for name, tool_dir in TOOL_DIR.items()}
    with ThreadPoolExecutor() as pool:
        jobs = {name: pool.submit(answers, checker, HERE / "policies" / f"{name}.json", TOOL_DIR[name])
                for name, checker in checkers.items()}
    for name, checker in checkers.items():
        record["sources"][name] = {"path": f"{TOOL_DIR[name]}/file_maintainability.py",
                                   "sha256": hashlib.sha256(checker.read_bytes()).hexdigest()}
        record["commits"], found = jobs[name].result()
        record["answers"][name] = share_repeats(found)
    text = dump(record)
    if not args.check:
        RECORDED.write_text(text, encoding="utf-8")
    elif RECORDED.read_text(encoding="utf-8") != text:
        sys.exit("The checkers do not give the recorded answers.")
    print("Recorded." if not args.check else "The checkers give the recorded answers.")


if __name__ == "__main__":
    main()
