# 0005. Share the pull request description check as identical copies

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision:** This repository owns `scripts/pr_body_check.py`, taken over from Standards Design. Each repository that uses it commits an identical copy, records its `SHA-256` digest, fails its own static check when the copy differs, and runs it in a small workflow of its own. The platforms and branch types come from that repository's `AGENTS.md`. The Repository Owner chose this on 2026-12-26, as [issue 47](https://github.com/Irvantri-Standards/standards-hub/issues/47) records. Merging the pull request that adds this record records the acceptance here.
- **Rationale:** Contributors and agents can check a description before they open a pull request, also offline. The names of the required checks in Standards Design and Pageworks stay, so no ruleset changes. Rejected: one reusable workflow. It needs `pull-requests: read` for runs started by hand, which the rules here do not allow, and it renames the required checks. It would be the better choice for many more repositories or for rules that change often, because an update is then one line.
- **Difference from the version of Standards Design:** the script reads only the table of platforms. Before, it read every table in that section, and in Array Framework it accepted operations such as `EXEC:local` as platforms.
- **Consequence:** A new version needs one R2 pull request in each repository. The check runs here from now on and is not required on `main`. Moving to a reusable workflow later keeps the same script.
- **Tracking:** [Issue #47](https://github.com/Irvantri-Standards/standards-hub/issues/47)
