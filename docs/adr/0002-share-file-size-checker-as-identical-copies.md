# 0002. Share the file-size checker as identical copies

- **Status:** Accepted
- **Date:** 2026-12-25
- **Decision:** This repository owns `scripts/file_maintainability.py`. Each repository that uses it commits an identical copy, records its `SHA-256` digest and the commit it came from, and fails its own static check when the copy differs. Its policy, exclusions and baseline stay its own. The Repository Owner chose this as Option A on 2026-12-25 at 19:29 UTC, as the [contract](https://github.com/Irvantri-Standards/standards-design/blob/main/07_Documentation/99_Plans/specs/2026-12-25-file-maintainability-contract.md) in Standards Design records. Merging the pull request that adds this record records the acceptance here.
- **Rationale:** Contributors and agents keep the command they use today, offline and before a pull request. Rejected: Option B, which runs the checker only from this repository in CI and leaves no local command.
- **Consequence:** A new checker version needs one R2 pull request in each repository. The contract governs behaviour, so a change to it comes first. This is the first code here that other repositories will run apart from a workflow, which [ADR 0001](0001-adopt-standards-design.md) names as a reason to revisit it. Its provisions still hold: the checker reads files, uses no secrets, needs no network access and adds no dependency. Moving to Option B later means deleting the copies and their digest checks.
- **Tracking:** [Issue #24](https://github.com/Irvantri-Standards/standards-hub/issues/24)
