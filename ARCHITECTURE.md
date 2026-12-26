# Architecture

How this repository works together with the other Irvantri Standards repositories. The [README](README.md) explains how to use each part, and [AGENTS.md](AGENTS.md) holds the rules for changing it.

## Purpose and boundary

This repository holds automation that more than one repository uses. It holds no standards, no neutrality policies and no application code. Nothing is deployed, and it stores no data between runs.

| Directory | Responsibility |
| --- | --- |
| `.github/workflows/` | The reusable workflows that other repositories call, and this repository's own CI |
| `scripts/` | Shared tools, this repository's own rule checks, and the lockfiles of its Python tools |
| `tests/` | Tests of the scripts, with recorded answers for the file-size checker |
| `.neutrality/` | What the neutrality scan covers in this repository |
| `docs/` | Decision Records and inspection reports |

## How the parts connect

```mermaid
flowchart LR
  caller["Calling repository<br/>CI on a pull request"] -->|"full commit SHA"| hub["standards-hub<br/>reusable workflow"]
  hub -->|"pinned commits"| design["standards-design<br/>checker, policies, trust manifest"]
  hub -->|"report artifact"| app["standards-neutrality<br/>GitHub App"]
  app -->|"check result"| caller
```

### Neutrality scan
1. A pull request in a calling repository starts its CI. After its own checks, the CI calls the workflow here at a full commit SHA.
2. The workflow checks out the pull request's head and fetches the trust manifest from `standards-design` at the commit in `TRUST_MANIFEST_REV`. The manifest names the commits of the checker and the policy, and the mode.
3. The checker reads the pull request's files as data and writes a report, which the workflow keeps as an artifact for 14 days.
4. The `standards-neutrality` App reads that evidence and publishes the check. The App runs outside this repository and accepts only workflow commits on its own list.

### Recorded editions
A scheduled workflow in `standards-design` calls the workflow here. It runs the comparison script of `standards-design` at a pinned commit, reads the public files of each active repository and returns a report. The caller decides what to do with it.

### File sizes
A pull request in a calling repository starts the workflow here, which checks out this repository at the workflow's own commit and the caller with its full history. The checker compares the two ends of the pull request under the caller's policy and prints its findings. Array Framework, Standards Design and Pageworks call it and keep an identical copy of the checker.

The checker is one file that needs only Python and Git. Other repositories keep identical copies of it and their own policies, so a change here does not reach them until they copy it ([ADR 0002](docs/adr/0002-share-file-size-checker-as-identical-copies.md)).

### Pull request descriptions
The checker is shared the same way ([ADR 0005](docs/adr/0005-share-the-pull-request-description-check.md)). Each repository runs its copy in a small workflow of its own, and the platforms and branch types come from that repository's `AGENTS.md`.

## Invariants

- A calling repository changes behavior only when it moves its own pin or copies a new version. Merging here changes nothing there.
- Commits on `main` stay reachable, because callers depend on them.
- Shared workflows read contents only, use no secrets and have a time limit.
- An incomplete scan, comparison or report fails. It is never reported as a pass.
- The recorded answers of the file-size checker are made independently of the checker they test.
- The checker, the policies and the mode of the neutrality scan come from `standards-design`, never from the pull request being scanned.

`scripts/verify.py` enforces the rules for workflows. Review covers the others.
