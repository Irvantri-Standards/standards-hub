"""Verify Check for standards-hub (H01 §5.3.1). Python 3.12 standard library only.

Checks the tracked files of the checkout that contains this script: AGENTS.md
limits, R2 paths against CODEOWNERS, workflow safety rules, relative Markdown
links, the other doc checks of G01 §5.8.9 and the pinned Python tools. Prints one
line per problem.

Exit codes: 0 no problems, 1 problems found, 2 the checks could not run.
"""

import re
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
OWNER = "@haryirfantri"
# Removing one of these from both AGENTS.md and CODEOWNERS must still fail.
REQUIRED_R2 = {"AGENTS.md", "CLAUDE.md", "GEMINI.md", ".github/", "docs/adr/", "scripts/", "tests/",
               "pyproject.toml", ".neutrality/"}
VERIFY = ".github/workflows/ci.yml"
VERIFY_TRIGGERS = {"pull_request", "push", "workflow_dispatch"}
PIP_LOCK, TOOLS_LOCK = "scripts/requirements-pip.txt", "scripts/requirements.txt"
INSTALLS = tuple(f"python3 -m pip install --require-hashes -r {lock}" for lock in (PIP_LOCK, TOOLS_LOCK))
VERIFY_COMMANDS = (*INSTALLS, "python3 -m ruff check", "python3 -m mypy", "python3 scripts/verify.py",
                   "python3 -m unittest discover -s tests")
OTHER_LOCKFILES = {"poetry.lock", "uv.lock", "Pipfile.lock", "pdm.lock", "pylock.toml"}
FORBIDDEN_TRIGGERS = {"pull_request_target", "workflow_run"}
SHIMS = ("CLAUDE.md", "GEMINI.md")
ADR_INDEX = "docs/adr/README.md"
SKILLS, SKILL_COPIES = ".agents/skills/", ".claude/skills/"


# --- Workflow files -------------------------------------------------------
# A reader for the block-style YAML used here. It refuses anything it does not
# understand, so unusual syntax fails the check instead of hiding from it.

class Unsupported(ValueError):
    """YAML outside the subset this reader understands."""


class Text(str):
    """A scalar with its line number and trailing comment."""

    line = 0
    comment = ""


KEY = re.compile(r"""("[^"\\]*"|'[^']*'|[A-Za-z0-9_][\w.\-]*):(?:\s+(.*))?$""")


def scalar(raw, number):
    raw = raw.strip()
    if raw[:1] in ('"', "'"):
        end = raw.find(raw[0], 1)
        if end < 0 or (raw[0] == '"' and "\\" in raw[:end]):
            raise Unsupported(f"line {number}: unsupported quoting")
        body, rest = raw[1:end], raw[end + 1:].strip()
        if rest and not rest.startswith("#"):
            raise Unsupported(f"line {number}: text after a quoted value")
    else:
        found = re.search(r"(?:^|\s)#", raw)
        body, rest = (raw[:found.start()].strip(), raw[found.start():].strip()) if found else (raw, "")
        if body[:1] in tuple("&*!{%@`?") and body != "{}":
            raise Unsupported(f"line {number}: unsupported YAML syntax")
        if body.startswith("[") and not re.fullmatch(r"\[[\w\s,./\-]*\]", body):
            raise Unsupported(f"line {number}: unsupported list syntax")
    value = Text(body)
    value.line, value.comment = number, rest.lstrip("#").strip()
    return value


class Line(NamedTuple):
    indent: int
    text: str
    number: int


class Reader:
    def __init__(self, source):
        self.lines = []
        self.position = 0
        for number, raw in enumerate(source.splitlines(), 1):
            text = raw.lstrip()
            if "\t" in raw[:len(raw) - len(text)]:
                raise Unsupported(f"line {number}: tab indentation")
            self.lines.append(Line(len(raw) - len(text), raw.strip(), number))

    def document(self):
        first = self.peek()
        document = self.node(first.indent) if first else {}
        if left := self.peek():
            raise Unsupported(f"line {left.number}: unexpected indentation")
        return document

    def peek(self):
        """The next line with content, or None."""
        while self.position < len(self.lines):
            line = self.lines[self.position]
            if line.text and not line.text.startswith("#"):
                return line
            self.position += 1
        return None

    def node(self, indent):
        current = self.peek()
        return self.sequence(indent) if current and current.text.startswith("- ") else self.mapping(indent)

    def sequence(self, indent):
        result = []
        while (current := self.peek()) and current.indent == indent and current.text.startswith("- "):
            inner = current.text[2:].lstrip()
            if KEY.match(inner):
                # A mapping that starts on the line of the dash: read it as if the dash were a space.
                below = indent + len(current.text) - len(inner)
                self.lines[self.position] = Line(below, inner, current.number)
                result.append(self.node(below))
            else:
                self.position += 1
                result.append(scalar(inner, current.number))
        return result

    def mapping(self, indent):
        result = {}
        while (current := self.peek()) and current.indent == indent and not current.text.startswith("- "):
            match = KEY.match(current.text)
            if not match:
                raise Unsupported(f"line {current.number}: unsupported YAML syntax")
            key = match[1].strip("\"'")
            if key in result:
                raise Unsupported(f"line {current.number}: duplicate key {key}")
            self.position += 1
            result[key] = self.value(match[2] or "", indent, current.number)
        return result

    def value(self, raw, indent, number):
        if re.fullmatch(r"[|>][+-]?(?:\s+#.*)?", raw):
            return self.block_text(indent, number)
        value = scalar(raw, number)
        if value or raw.startswith(('"', "'")):
            return value
        following = self.peek()
        if following and (following.indent > indent
                          or following.indent == indent and following.text.startswith("- ")):
            return self.node(following.indent)
        return value

    def block_text(self, parent, number):
        body = []
        while self.position < len(self.lines):
            line = self.lines[self.position]
            if line.text and line.indent <= parent:
                break
            body.append(line.text)
            self.position += 1
        value = Text("\n".join(body).strip())
        value.line = number
        return value


def read_yaml(source):
    return Reader(source).document()


def as_map(value):
    return value if isinstance(value, dict) else {}


def names(value):
    """Trigger names, whether written as a mapping, a list or one word."""
    if isinstance(value, str):
        return set(re.findall(r"[\w-]+", value))
    return set(value or ())


def check_permissions(value, where):
    if value == "{}":
        return []
    if isinstance(value, dict) and set(value) <= {"contents"} and set(value.values()) <= {"read", "none"}:
        return []
    return [f"{where}: permissions must grant no more than contents: read"]


def check_uses(uses, where):
    where = f"{where}: line {uses.line}"
    if re.fullmatch(r"\./\.github/workflows/[\w.-]+", uses):
        return []
    if not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", uses):
        return [f"{where}: {uses} is not pinned to a full commit SHA"]
    return [] if uses.comment else [f"{where}: {uses} has no version comment"]


def check_workflow(path, source):
    try:
        workflow = read_yaml(source)
    except Unsupported as error:
        return [f"{path}: cannot be checked, {error}"]
    problems = []
    if re.search(r"\bsecrets\s*(?:[.\[:]|\))", source):
        problems.append(f"{path}: workflows here must not use secrets")
    if "permissions" not in workflow:
        problems.append(f"{path}: top-level permissions are missing")
    else:
        problems += check_permissions(workflow["permissions"], path)
    for trigger in sorted(names(workflow.get("on")) & FORBIDDEN_TRIGGERS):
        problems.append(f"{path}: trigger {trigger} is not allowed")
    jobs = as_map(workflow.get("jobs"))
    if not jobs:
        problems.append(f"{path}: no readable jobs")
    for name, job in jobs.items():
        where = f"{path}: job {name}"
        if not isinstance(job, dict):
            problems.append(f"{where} is not a block mapping")
            continue
        if "permissions" in job:
            problems += check_permissions(job["permissions"], where)
        if "uses" in job:
            problems += check_uses(job["uses"], where)
            continue
        if not re.fullmatch(r"[1-9]\d*", str(job.get("timeout-minutes", ""))):
            problems.append(f"{where} has no timeout-minutes")
        steps = job.get("steps")
        if not isinstance(steps, list) or not all(isinstance(step, dict) for step in steps):
            problems.append(f"{where} has no readable steps")
            continue
        for step in steps:
            if "uses" not in step:
                continue
            problems += check_uses(step["uses"], where)
            if step["uses"].startswith("actions/checkout@") and \
                    as_map(step.get("with")).get("persist-credentials") != "false":
                problems.append(f"{where}: line {step['uses'].line}: checkout must set persist-credentials: false")
    return problems + (check_verify(workflow) if path == VERIFY else [])


def check_verify(workflow):
    """The Verify Check must run on every pull request and must not be skippable."""
    problems = []
    on = workflow.get("on")
    for trigger in sorted(VERIFY_TRIGGERS - names(on)):
        problems.append(f"{VERIFY}: trigger {trigger} is missing")
    for trigger, options in as_map(on).items():
        if set(as_map(options)) & {"paths", "paths-ignore"}:
            problems.append(f"{VERIFY}: {trigger} must not filter paths")
    if as_map(as_map(on).get("pull_request")):
        problems.append(f"{VERIFY}: pull_request must have no filters")
    job = as_map(as_map(workflow.get("jobs")).get("verify"))
    steps = job.get("steps") if isinstance(job.get("steps"), list) else []
    # A name or matrix changes the check's name; needs or if can skip it, which GitHub counts as passed.
    for key in sorted(set(job) - {"runs-on", "timeout-minutes", "permissions", "steps"}):
        problems.append(f"{VERIFY}: job verify must not set {key}")
    for item in map(as_map, steps):
        if "if" in item or "continue-on-error" in item:
            problems.append(f"{VERIFY}: job verify must not skip a step or ignore its failure")
    commands = {str(as_map(step).get("run", "")) for step in steps}
    for command in VERIFY_COMMANDS:
        if command not in commands:
            problems.append(f"{VERIFY}: job verify must run {command}")
    for command in sorted(commands):
        if re.search(r"\bpip3? install\b", command) and command not in INSTALLS:
            problems.append(f"{VERIFY}: job verify must install only from the lockfiles")
    return problems


# --- AGENTS.md and CODEOWNERS ---------------------------------------------

def check_agents(source):
    problems = []
    if len(source.splitlines()) > 150:
        problems.append("AGENTS.md: more than 150 lines")
    if len(source) > 24_000:
        problems.append("AGENTS.md: more than 24,000 characters")
    return problems


def check_session_rule(source):
    """The session rule states the full context window and the 90% checkpoint (G01 §5.10.6)."""
    rule = re.search(r"^- \*\*Sessions\b[^\n]*", without_code(source), re.MULTILINE)
    return [f"AGENTS.md: the session rule does not mention {point}"
            for point in ("full context window", "`90%`") if not rule or point not in rule[0]]


def check_owners(agents, owners):
    section = re.search(r"^### R2 paths[^\n]*\n(.*?)(?=^#|\Z)", agents, re.MULTILINE | re.DOTALL)
    listed = set(re.findall(r"^- `([^`]+)`", section[1], re.MULTILINE)) if section else set()
    owned, problems = set(), []
    for line in owners.splitlines():
        fields = line.split("#")[0].split()
        if not fields:
            continue
        if fields[1:] != [OWNER] or not re.fullmatch(r"/[\w./-]+", fields[0]):
            problems.append(f"CODEOWNERS: {fields[0]} must be a plain /path owned only by {OWNER}")
        owned.add(fields[0].removeprefix("/"))
    problems += [f"CODEOWNERS: R2 path {p} is missing" for p in sorted((listed | REQUIRED_R2) - owned)]
    problems += [f"AGENTS.md: R2 path {p} is missing" for p in sorted((owned | REQUIRED_R2) - listed)]
    return problems


# --- Python tools (H01 §5.4.2, §5.4.6 item 1) ------------------------------

def check_lockfile(path, source):
    """Every requirement needs one exact version and at least one hash."""
    entries = re.sub(r"^\s*#.*$", "", source, flags=re.MULTILINE).replace("\\\n", " ").splitlines()
    entries = [entry.strip() for entry in entries if entry.strip()]
    pinned = re.compile(r"[\w.-]+==[\w.+!-]+(?:\s+--hash=sha256:[0-9a-f]{64})+")
    problems = [f"{path}: {entry.split()[0]} needs an exact version and hashes"
                for entry in entries if not pinned.fullmatch(entry)]
    return problems if entries else [f"{path}: no requirements"]


def check_other_lockfiles(tracked):
    return [f"{path}: lockfile of another package manager; this repository uses pip"
            for path in sorted(tracked) if path.rsplit("/", 1)[-1] in OTHER_LOCKFILES]


# --- Markdown links -------------------------------------------------------

def without_code(source):
    source = re.sub(r"<!--.*?-->", "", source, flags=re.DOTALL)
    return re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)", "", source, flags=re.MULTILINE | re.DOTALL)


def anchors(source):
    found: set[str] = set()
    counts: dict[str, int] = {}
    for heading in re.findall(r"^#{1,6}\s+(.+?)\s*#*\s*$", without_code(source), re.MULTILINE):
        text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading).lower()
        slug = re.sub(r"[^\w\- ]", "", text).replace(" ", "-")
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        found.add(f"{slug}-{count}" if count else slug)
    return found


def check_links(path, source, root, tracked):
    problems = []
    text = re.sub(r"(`+)[^`\n]+\1", "", without_code(source))
    targets = re.findall(r"\]\(\s*<?([^)\s>]+)", text)
    targets += re.findall(r"^ {0,3}\[[^\]\n]+\]:\s*<?([^>\s]+)", text, re.MULTILINE)
    for target in targets:
        if re.match(r"[a-z][a-z0-9+.-]*:|//", target, re.IGNORECASE):
            continue
        name, _, fragment = unquote(target).partition("#")
        base = root if name.startswith("/") else (root / path).parent
        resolved = (base / name.lstrip("/")).resolve() if name else (root / path).resolve()
        relative = resolved.relative_to(root).as_posix() if resolved.is_relative_to(root) else None
        if relative is None or not (relative in tracked or relative == "."
                                    or any(p.startswith(relative + "/") for p in tracked)):
            problems.append(f"{path}: broken link {target}")
        elif fragment and relative.endswith(".md") \
                and fragment not in anchors(resolved.read_text(encoding="utf-8")):
            problems.append(f"{path}: missing heading {target}")
    return problems


# --- Other doc checks (G01 §5.8.9, items 1, 3, 5 and 6) --------------------

SPAN = re.compile(r"(`+)([^`\n]+)\1")


def check_quoted_paths(path, source, tracked):
    """Every word in a code span that looks like a path must exist here. `*` may stand for part of a name.

    To quote a path of another repository, make it the text of a link to that repository.
    """
    problems = []
    text = re.sub(r"\[[^\]\n]*\]\(https?://[^)\s]*\)", "", without_code(source))
    for word in (word for span in SPAN.finditer(text) for word in span[2].split()):
        name = word.removeprefix("@").removeprefix("./")
        if name == "N/A" or not re.fullmatch(r"[\w.*-]+(?:/[\w.*-]+)*/?", name):
            continue
        if "/" in name:
            pattern = name + "*" if name.endswith("/") else name
            found = any(fnmatchcase(p, pattern) or p.startswith(name + "/") for p in tracked)
        elif re.search(r"\.[a-z]+$", name):
            found = any(fnmatchcase(p.rsplit("/", 1)[-1], name) for p in tracked)
        else:
            continue
        if not found:
            problems.append(f"{path}: quoted path {word} does not exist")
    return problems


def check_sections(source):
    """References in AGENTS.md to its own sections: `AGENTS.md §N`, or §N outside a code span.

    References to a standard are written in a code span, or follow its code or a quoted name.
    """
    text = without_code(source)
    sections = set(re.findall(r"^#{2,6} (\d+(?:\.\d+)*)\.?\s", text, re.MULTILINE))
    named = re.findall(r"AGENTS\.md`? §(\d+(?:\.\d+)*)", text)
    plain = SPAN.sub("`", text)
    own = re.findall(r"(?<![A-Z]\d\d )(?<!` )(?<!`)§(\d+(?:\.\d+)*)", plain)
    return [f"AGENTS.md: section §{number} does not exist" for number in sorted({*named, *own} - sections)]


def check_adr_index(index, tracked):
    records = (p.removeprefix("docs/adr/") for p in sorted(tracked) if p.startswith("docs/adr/") and p != ADR_INDEX)
    return [f"{ADR_INDEX}: {name} is not listed" for name in records if f"({name})" not in index]


def check_shim(path, source):
    lines = [line for line in source.splitlines() if line.strip()]
    if lines[:1] != ["@AGENTS.md"]:
        return [f"{path}: must start with @AGENTS.md"]
    return [f"{path}: must only import AGENTS.md and point to it"] if len(lines) > 2 else []


def check_skills(tracked, read):
    problems = []
    names = {p.removeprefix(folder) for folder in (SKILLS, SKILL_COPIES) for p in tracked if p.startswith(folder)}
    for name in sorted(names):
        if not {SKILLS + name, SKILL_COPIES + name} <= tracked or read(SKILLS + name) != read(SKILL_COPIES + name):
            problems.append(f"{SKILL_COPIES}{name}: differs from its source in {SKILLS}")
    return problems


# --- Entry point ----------------------------------------------------------

def tracked_files(root):
    listing = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], check=True, capture_output=True)
    return {name for name in listing.stdout.decode("utf-8").split("\0") if name}


def verify(root, tracked):
    root = root.resolve()

    def read(path):
        return (root / path).read_text(encoding="utf-8")

    needed = ("AGENTS.md", ".github/CODEOWNERS", VERIFY, ADR_INDEX, *SHIMS, PIP_LOCK, TOOLS_LOCK)
    problems = [f"{path}: missing" for path in needed if path not in tracked]
    if problems:
        return problems
    problems += check_agents(read("AGENTS.md"))
    problems += check_session_rule(read("AGENTS.md"))
    problems += check_owners(read("AGENTS.md"), read(".github/CODEOWNERS"))
    problems += check_sections(read("AGENTS.md"))
    problems += check_adr_index(read(ADR_INDEX), tracked)
    problems += check_skills(tracked, lambda path: (root / path).read_bytes().replace(b"\r\n", b"\n"))
    problems += check_other_lockfiles(tracked)
    for path in (PIP_LOCK, TOOLS_LOCK):
        problems += check_lockfile(path, read(path))
    for path in SHIMS:
        problems += check_shim(path, read(path))
    for path in ("AGENTS.md", "ARCHITECTURE.md", *SHIMS):
        if path in tracked:
            problems += check_quoted_paths(path, read(path), tracked)
    for path in sorted(tracked):
        if re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", path):
            problems += check_workflow(path, read(path))
        elif path.lower().endswith(".md"):
            problems += check_links(path, read(path), root, tracked)
    return problems


def main():
    try:
        problems = verify(ROOT, tracked_files(ROOT))
    except (OSError, UnicodeDecodeError, subprocess.CalledProcessError) as error:
        print(f"verify: could not run: {error}", file=sys.stderr)
        return 2
    for problem in problems:
        print(problem)
    print(f"verify: {len(problems)} problem(s)" if problems else "verify: passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
