"""Build the fixed Git repository that every file-size checker fixture runs on."""

import hashlib
import os
import subprocess
from pathlib import Path

# Fixed identity and dates give the same commits on every machine. No user or system Git settings apply.
GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
           "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z"}


def lines(count):
    return b"x\n" * count


def unique(seed, size):
    """Text on one line that no other file resembles, so that Git pairs only the intended renames."""
    blocks = (hashlib.sha256(f"{seed} {index}".encode()).hexdigest() for index in range(size // 64 + 1))
    return "".join(blocks)[:size].encode()


# Files present before the main change, so that the change can rename, shrink or delete them.
BEFORE = {
    "seed.md": lines(1),
    "history/same-role.tsx": b"same role\n" * 450,
    "history/other-role.tsx": b"other role\n" * 450,
    "history/deleted-review.txt": unique("deleted-review", 60000),
    "history/deleted-critical.txt": unique("deleted-critical", 100001),
    "history/deleted-normal.txt": unique("deleted-normal", 100),
    "history/shrinks-to-warning.txt": unique("shrinks-to-warning", 60000),
    "history/shrinks-to-normal.txt": unique("shrinks-to-normal", 60000),
    "history/shrinks-to-empty.txt": unique("shrinks-to-empty", 60000),
    "history/grows.txt": unique("grows", 60000),
    "history/becomes-symlink.txt": unique("becomes-symlink", 60000),
    "history/becomes-binary.txt": unique("becomes-binary", 60000),
}
ADDED = {
    # Byte boundaries, each on one unterminated line.
    **{f"bytes/{size:06}.txt": b"x" * size for size in (29999, 30000, 59999, 60000, 100000, 100001)},
    # Line boundaries for a UI component.
    **{f"lines/{count}.tsx": lines(count) for count in (250, 251, 400, 401)},
    "lines/250-and-unterminated.tsx": lines(250) + b"x",
    "lines/400-and-unterminated.tsx": lines(400) + b"x",
    "lines/few-lines-many-bytes.tsx": b"x" * 60000,
    "lines/many-lines-critical-bytes.tsx": b"x" * 250 + b"\n" + b"x" * 100000 + lines(401),
    # Text edge cases.
    "text/empty.txt": b"",
    "text/lf.tsx": b"ab\n" * 251,
    "text/crlf.tsx": b"ab\r\n" * 251,
    "text/cr-only.tsx": b"ab\r" * 500,
    "text/multibyte.txt": "é".encode() * 15000,
    "text/café with space.txt": b"x" * 30000,
    "text/binary-nul.dat": b"\0" * 60000,
    "text/binary-not-utf8.dat": b"\xff" * 60000,
    # Built-in roles, one line above the preferred or review value.
    "AGENTS.md": lines(151),
    "README.md": lines(251),
    "docs/Topic-Index.md": lines(401),
    "ARCHITECTURE.md": lines(501),
    "DESIGN.md": lines(301),
    "src/module.py": lines(501),
    "src/test_module.py": lines(501),
    "src/tests/helper.py": lines(801),
    "src/module.spec.ts": lines(501),
    "src/components/Panel.tsx": lines(401),
    "docs/unclassified.md": lines(2000),
    # Paths that one repository's policy treats specially.
    "01_Standards/A01_Example.md": lines(601),
    "Library-Index.md": lines(401),
    "05_Records/Records-Index.md": lines(401),
    "05_Records/REC-A01-001_Example.md": b"x" * 60000,
    "06_Dependencies/Dependencies-Manifest.md": lines(401),
    "07_Documentation/Library-Revision-History.md": b"x" * 60000,
    "02_Assets/AST-D01-02_Design-Tokens.css": b"x" * 60000,
    "SAF-CORE.md": lines(1001),
    "scripts/example.test.mjs": lines(501),
    "docs/audits/framework/pilot1-finalized/report.md": b"x" * 60000,
    "docs/audits/framework/pilot2/plan-draft.md": b"x" * 60000,
    # Generated and vendored paths.
    "package-lock.json": b"x" * 60000,
    "bun.lock": b"x" * 100,
    "dist/app.js": b"x" * 60000,
    "check-report/report.md": b"x" * 60000,
    ".agents/skills/archify/tool.mjs": b"x" * 60000,
    "06_Dependencies/vendor/library.js": b"x" * 60000,
}


def build(root):
    """Create the repository at `root` and return its named commits."""
    root.mkdir(parents=True)

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, env={**os.environ, **GIT_ENV}, text=True).strip()

    def write(files):
        for name, data in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    def commit(message, gitlinks=()):
        git("add", "--all")
        for path, target in gitlinks:
            # A gitlink names a commit in another repository. The commit need not exist here.
            git("update-index", "--add", "--cacheinfo", f"160000,{target},{path}")
        git("commit", "--quiet", "--message", message)
        return git("rev-parse", "HEAD")

    git("init", "--quiet", "--initial-branch=main")
    git("config", "core.autocrlf", "false")
    git("config", "core.symlinks", "true")
    write(BEFORE)
    commits = {"before": commit("before")}

    write(ADDED)
    history = root / "history"
    (history / "same-role.tsx").rename(history / "same-role-renamed.tsx")
    (history / "other-role.tsx").rename(history / "other-role.test.tsx")
    for name in ("deleted-review.txt", "deleted-critical.txt", "deleted-normal.txt", "becomes-symlink.txt"):
        (history / name).unlink()
    (history / "shrinks-to-warning.txt").write_bytes(unique("shrinks-to-warning", 30000))
    (history / "shrinks-to-normal.txt").write_bytes(unique("shrinks-to-normal", 100))
    (history / "shrinks-to-empty.txt").write_bytes(b"")
    (history / "grows.txt").write_bytes(unique("grows", 100001))
    (history / "becomes-binary.txt").write_bytes(b"\0" * 60000)
    (history / "becomes-symlink.txt").symlink_to("grows.txt")
    (root / "text" / "symlink.txt").symlink_to("../bytes/100001.txt")
    commits["after"] = commit("after", [("external", commits["before"])])

    # `side` leaves `after` before `main` moves on: only the change on `side` may be reported.
    git("checkout", "--quiet", "-b", "side")
    write({"diverged/on-side.txt": b"x" * 60000})
    commits["side"] = commit("side", [("external", commits["before"])])
    git("checkout", "--quiet", "main")
    write({"diverged/on-main.txt": b"y" * 60000})
    commits["main"] = commit("main", [("external", commits["before"])])

    git("checkout", "--quiet", "--orphan", "unrelated")
    commits["unrelated"] = commit("unrelated", [("external", commits["before"])])
    git("checkout", "--quiet", "--force", "main")
    return commits


def sibling(root):
    """Create a second, unrelated checkout with one finding of its own."""
    root.mkdir(parents=True)
    (root / "sibling.txt").write_bytes(b"x" * 60000)
    env = {**os.environ, **GIT_ENV}
    for args in (["init", "--quiet"], ["add", "--all"], ["commit", "--quiet", "--message", "sibling"]):
        subprocess.check_call(["git", *args], cwd=Path(root), env=env)
