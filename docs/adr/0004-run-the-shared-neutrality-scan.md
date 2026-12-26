# 0004. Run the shared neutrality scan here

- **Status:** Accepted
- **Date:** 2026-12-26
- **Decision:** Pull requests into `main` run `neutrality-verify.yml` of this repository in enforcing mode (`H01 §5.10`, `G01 §5.12`), pinned to `a17e3e0`, the commit the other three repositories use. `.neutrality/profile.json` declares the environments, operations and dependency decisions. The scan uses the existing policy for this repository in Standards Design. Merging the pull request that adds this record records the Repository Owner's acceptance.
- **Rationale:** The policy names only `README.md` and `.github/workflows/`. The checker scans every other tracked file as shared code, the strictest class, so nothing is left out. A trial on `main` found nothing blocking. Rejected for now: a wider policy, which would only relax the class of documents and tests, and would need a new trust manifest, a new workflow commit and a change to the App.
- **Consequence:** A machine path or host-only import in any file here, a document included, blocks the scan until it is reworded or the policy is widened. Workflows are reviewed by hand for this, because the checker applies fewer rules to them. The pin moves only after the App accepts the new commit. Requiring the App check on `main` is a separate ruleset change by the Repository Owner.
- **Tracking:** [Issue #23](https://github.com/Irvantri-Standards/standards-hub/issues/23)
