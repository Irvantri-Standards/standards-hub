# 0003. Use Ruff and mypy, installed by pip

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision:** The check command runs Ruff as the linter and mypy as the type checker over `scripts/` and `tests/` (`H01 §5.4.3`). `pip` is the only package manager. `scripts/requirements-pip.txt` pins it and `scripts/requirements.txt` pins the tools, each with an exact version and hashes, and `verify` installs only from these two files (`H01 §5.4.2`). The Repository Owner approved the tools on 2026-12-26. Merging the pull request that adds this record records the acceptance.
- **Rationale:** Standards Design uses the same tools at the same versions, so one set of settings and updates applies to both. Rejected: no linter or type checker, which `H01 §5.4.3` allows only where the language has none, and different tools, which bring no benefit here.
- **Consequence:** These are the first dependencies of this repository. `verify` downloads them on every run, so an outage of the Python package index can block a merge. Updates arrive as monthly R2 pull requests. Scripts keep using only the standard library, so `scripts/file_maintainability.py` still runs elsewhere without an install. A Ruff or mypy finding in that file is fixed under its contract ([ADR 0002](0002-share-file-size-checker-as-identical-copies.md)), because other repositories copy it.
- **Tracking:** [Issue #31](https://github.com/Irvantri-Standards/standards-hub/issues/31)
