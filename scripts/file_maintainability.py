"""Report file maintainability findings for a Git range or tracked inventory (H01 §5.9).

Maintained in Irvantri-Standards/standards-hub. Other repositories keep an identical copy: change it there.
"""

import argparse
import json
import subprocess
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

# Where Git runs. main() replaces it with the top level of the checkout to scan.
ROOT = Path(__file__).resolve().parent
SOURCE = {".c", ".cpp", ".css", ".go", ".html", ".js", ".jsx", ".mjs", ".py", ".rs",
          ".sh", ".sql", ".ts", ".tsx", ".vue"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def matches(path, patterns):
    return any(fnmatchcase(path, pattern) for pattern in patterns)


def role_for(path, policy):
    for role, patterns in policy["paths"].items():
        if matches(path, patterns):
            return role
    file = PurePosixPath(path)
    name = file.name.lower()
    suffix = file.suffix.lower()
    if name == "agents.md":
        return "agent instructions"
    if name == "readme.md":
        return "README"
    if "index" in name and suffix == ".md":
        return "register"
    if name in ("architecture.md", "design.md"):
        return "architecture or design"
    if suffix in SOURCE:
        if "/tests/" in f"/{path}/" or name.startswith("test_") or ".test." in name or ".spec." in name:
            return "test"
        if suffix in {".jsx", ".tsx", ".vue"}:
            return "UI component"
        return "source"
    return "text"


def measure(path, data, policy):
    for reason, patterns in policy["exclusions"].items():
        if matches(path, patterns):
            severity = "generated" if reason == "generated" else "excluded"
            return {"path": path, "role": reason, "bytes": len(data), "severity": severity}
    try:
        decoded = data.decode("utf-8")
        if "\0" in decoded:
            return None
    except UnicodeDecodeError:
        return None
    lines = data.count(b"\n") + bool(data and not data.endswith(b"\n"))
    role = role_for(path, policy)
    preferred, review = policy["lines"].get(role, (float("inf"), float("inf")))
    warning_bytes, review_bytes, critical_bytes = policy["bytes"]
    size = len(data)
    severity = "normal"
    if lines > preferred or size >= warning_bytes:
        severity = "warning"
    if lines > review or size >= review_bytes:
        severity = "review"
    if size > critical_bytes:
        severity = "critical"
    return {"path": path, "role": role, "lines": lines, "bytes": size, "severity": severity}


def changed_paths(base, head):
    fields = git("diff", "--raw", "--no-abbrev", "-z", "--find-renames", "--diff-filter=ADMRT",
                 "--ignore-submodules=none", base, head, "--").decode("utf-8", "surrogateescape").split("\0")
    i = 0
    while fields[i]:
        old_mode, new_mode, old_id, new_id, status = fields[i][1:].split()
        old_path = path = fields[i + 1]
        i += 2
        if status.startswith("R"):
            path = fields[i]
            i += 1
        # Gitlinks and symbolic links do not have regular file contents.
        old_blob = old_id if old_mode.startswith("100") else None
        new_blob = new_id if new_mode.startswith("100") else None
        yield old_path if old_blob else None, path, old_blob, new_blob


def inventory(policy):
    paths = git("ls-files", "-z").decode("utf-8", "surrogateescape").split("\0")
    for name in paths:
        path = ROOT / name
        if name and not path.is_symlink() and path.is_file():
            finding = measure(name, path.read_bytes(), policy)
            if finding and finding["severity"] in ("review", "critical", "generated"):
                yield finding


def review(base, head, policy):
    base = git("merge-base", base, head).decode().strip()
    for old_path, path, old_blob, new_blob in changed_paths(base, head):
        old = measure(old_path, git("cat-file", "blob", old_blob), policy) if old_blob else None
        old = old or {}
        finding = measure(path, git("cat-file", "blob", new_blob), policy) if new_blob else None
        if new_blob is None and old.get("severity") in ("review", "critical"):
            finding = {"path": path, "role": old["role"], "lines": 0, "bytes": 0, "severity": "normal"}
        if not finding or finding["severity"] == "excluded":
            continue
        severity = finding["severity"]
        if severity == "normal" and old.get("severity") not in ("review", "critical"):
            continue
        if severity in ("normal", "warning") and old.get("severity") in ("review", "critical"):
            action = "Retire resolved excess"
        elif severity == "generated":
            action = "Review generated size separately"
        elif severity == "critical":
            action = "Record rationale, owner and follow-up"
        elif severity == "review":
            action = "Review organization and size"
        else:
            action = "Review readability during normal review"
        finding.update(old_path=old_path, previous_severity=old.get("severity"),
                       byte_delta=finding["bytes"] - old.get("bytes", 0), action=action)
        if "lines" in finding:
            finding["line_delta"] = finding["lines"] - old.get("lines", 0)
        yield finding


def load_policy(path):
    policy = json.loads(path.read_text(encoding="utf-8"))
    try:
        for key in ("paths", "exclusions", "lines"):
            for name, values in policy[key].items():
                if not isinstance(values, list):
                    raise TypeError(f"{key}: {name} is not a list")
        pairs = [(preferred, review) for preferred, review in policy["lines"].values()]
        warning, large, critical = policy["bytes"]
        # Comparing the limits fails if one of them is not a number.
        sorted([warning, large, critical, *(limit for pair in pairs for limit in pair), 0])
    except KeyError as exc:
        raise ValueError(f"missing key {exc}") from exc
    except (AttributeError, TypeError, ValueError) as exc:
        raise ValueError(f"wrong structure: {exc}") from exc
    return policy


def main():
    global ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--inventory", action="store_true")
    mode.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--policy", type=Path, default=Path(__file__).with_name("file-maintainability.json"))
    parser.add_argument("--repo", type=Path, default=ROOT,
                        help="a directory in the checkout to scan (default: the checkout that contains this script)")
    args = parser.parse_args()
    try:
        policy = load_policy(args.policy)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"File maintainability comparison unavailable: policy {args.policy}: {exc}\n")
    try:
        ROOT = args.repo
        ROOT = Path(git("rev-parse", "--show-toplevel").decode("utf-8", "surrogateescape").rstrip("\r\n"))
        results = list(inventory(policy) if args.inventory else review(args.base, args.head, policy))
    except (OSError, subprocess.CalledProcessError) as exc:
        missing = isinstance(exc, FileNotFoundError) and exc.filename == "git"
        hint = "Missing required runtime: git. Install Git and retry. " if missing else ""
        parser.exit(2, f"{hint}File maintainability comparison unavailable: {exc}\n")
    print(json.dumps(results, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
