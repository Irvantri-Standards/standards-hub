# standards-hub

The home for anything that applies across all Irvantri Standards repositories. Something used by only one repository belongs in that repository.

## What is here

| Item | Purpose | Used by |
| --- | --- | --- |
| [`neutrality-verify.yml`](.github/workflows/neutrality-verify.yml) | Reusable workflow that scans a pull request for platform dependencies. The trust manifest in `standards-design` sets the mode | `standards-design`, `standards-array-framework`, `standards-pageworks`, this repository |
| [`edition-watch.yml`](.github/workflows/edition-watch.yml) | Reusable workflow that reports repositories whose recorded edition of a standard is behind the approved one. It covers the active repositories listed in `standards-design` and returns a report to its caller | `standards-design` |
| [`file-maintainability.yml`](.github/workflows/file-maintainability.yml) | Reusable workflow that runs the checker below on a pull request, with the caller's policy | `standards-design`, `standards-array-framework`, `standards-pageworks` |
| [`file_maintainability.py`](scripts/file_maintainability.py) | Checker that reports large files (`H01 §5.9`). Its findings are advice and never fail a run. Other repositories keep an identical copy ([ADR 0002](docs/adr/0002-share-file-size-checker-as-identical-copies.md)) | `standards-design`, `standards-array-framework`, `standards-pageworks` |
| [`pr_body_check.py`](scripts/pr_body_check.py) | Checker for the description and the branch name of a pull request (`G01 §5.5`). Other repositories keep an identical copy ([ADR 0005](docs/adr/0005-share-the-pull-request-description-check.md)) | This repository, `standards-design`, `standards-array-framework`, `standards-pageworks` |

## How it is used

Other repositories call a workflow at a full commit SHA, never at a branch. The workflows have read-only access to contents (`contents: read`) and use no secrets.

### `neutrality-verify.yml`

- **Runs on:** pull requests. On any other event its job is skipped.
- **Input:** `prior`, required. `pass` or `fail`, the result of the caller's own Verify job.
- **Outputs:** none. It uploads the report as the artifact `neutrality-report-<head SHA>`, kept for 14 days. The `standards-neutrality` GitHub App reads that evidence and publishes the check.
- **Fails when:** the scan finds a blocking problem or cannot finish.

```yaml
shared-neutrality:
  if: ${{ always() && github.event_name == 'pull_request' && github.base_ref == 'main' }}
  needs: verify
  permissions:
    contents: read
  uses: Irvantri-Standards/standards-hub/.github/workflows/neutrality-verify.yml@<full commit SHA> # <hub pull request>
  with:
    prior: ${{ needs.verify.result == 'success' && 'pass' || 'fail' }}
```

### `edition-watch.yml`

- **Input:** `at`, optional and for testing. Reads repositories at past commits, written as `Irvantri-Standards/<repository>=<full SHA>` and separated by spaces.
- **Outputs:** `action_needed` is `true` when a repository is behind or its record has a problem, otherwise `false`. `report` is the Markdown report. The workflow only reports; the caller decides what to do.
- **Fails when:** a source cannot be read. Never treat a failed run as current.

```yaml
compare:
  permissions:
    contents: read
  uses: Irvantri-Standards/standards-hub/.github/workflows/edition-watch.yml@<full commit SHA> # <hub pull request>
```

### `file-maintainability.yml`

- **Runs on:** pull requests. On any other event its job is skipped.
- **Input:** `policy`, required. The path of the policy file in the calling repository.
- **Output:** the findings as JSON in the log of the step "Report file size findings". Findings are advice and never fail the job, whatever their severity.
- **Fails when:** the report cannot be made, for example without a readable policy or with an unknown commit. Keep the job out of the required checks, so that this does not block a merge.
- **Version:** the checker comes from the same commit as the workflow, so one pin covers both.

```yaml
file-sizes:
  permissions:
    contents: read
  uses: Irvantri-Standards/standards-hub/.github/workflows/file-maintainability.yml@<full commit SHA> # <hub pull request>
  with:
    policy: scripts/file-maintainability.json
```

### `file_maintainability.py`

Needs Python 3.12 and Git, and installs nothing.

```sh
python3 scripts/file_maintainability.py --inventory --repo <checkout> --policy <policy file>
python3 scripts/file_maintainability.py --base <commit> --head <commit> --repo <checkout> --policy <policy file>
```

- **Defaults:** `--repo` is the checkout that contains the script, `--policy` is `file-maintainability.json` beside the script, and `--head` is `HEAD`. This repository has no policy of its own, so name one here.
- **Output:** a JSON list of findings, with exit code `0` whatever their severity.
- **Fails when:** the report cannot be made, for example without Git or with an unknown commit or a bad policy. The exit code is `2`, standard output is empty and standard error gives the cause. Never treat that as a clean report.

### `pr_body_check.py`

Needs Python 3.12 and installs nothing. It reads the platform table and the line `Branch types:` from the `AGENTS.md` one folder above the script, or from `--agents`.

```sh
python3 scripts/pr_body_check.py --body-file <file> --branch <branch>
```

- **Platform:** a name from the platform table, or `human author` when no agent opened the pull request (`G01 §5.1.5`).
- **In CI:** without `--body-file` it reads the pull request from the event file of GitHub. Pull requests by Automation pass, and each rule applies from its own start date.
- **Exit codes:** `0` when the description conforms, `1` with one line for each problem, `2` when it cannot check, for example without a platform table.

## Upgrade or roll back

A change here reaches a repository only when that repository updates its pin.

1. Merge the change here and note the full SHA of the merge commit on `main`.
2. For `neutrality-verify.yml` only, the Repository Owner adds that SHA to the App's accepted commits and keeps the previous one there during the move. The App refuses a commit it does not list. See the [App's setup notes](https://github.com/Irvantri-Standards/standards-design/blob/main/08_Tools/platform-neutrality/tier-a2-invocation-verifier.md).
3. In each calling repository, open a pull request that changes the SHA and its comment. Move one repository at a time.

To roll back, open a pull request in the calling repository that restores the previous SHA. For `neutrality-verify.yml`, the App must still accept that commit, and the repository's entry in the trust manifest must not have changed since. Nothing needs to be reverted here first.

## Rulesets

| Ruleset | Applies to | What it does |
| --- | --- | --- |
| [`Protect main`](https://github.com/Irvantri-Standards/standards-hub/rules/30508853) | `main` | Requires a pull request with squash merge, the check `verify` and an up-to-date branch, and blocks force pushes and deletion |
| [`Neutrality`](https://github.com/Irvantri-Standards/standards-hub/rules/30549094) | `main` | Requires the `standards-neutrality` App check. Only the Repository Owner disables it, for example while the App has an outage |
| [`enforcing-test`](https://github.com/Irvantri-Standards/standards-hub/rules/30486934) | `enforcing-test` | Requires the `standards-neutrality` App check, for rehearsals only |

## Where the rules live

[ARCHITECTURE.md](ARCHITECTURE.md) describes how the parts connect.

The standards, the neutrality checker, its policies and the trust manifest are in [standards-design](https://github.com/Irvantri-Standards/standards-design). The check runs in enforcing mode under [REC-A04-113](https://github.com/Irvantri-Standards/standards-design/blob/main/05_Records/REC-A04-113_Enforcing-Neutrality-Mode-Decision.md). Work on it is tracked in the [issues of standards-design](https://github.com/Irvantri-Standards/standards-design/issues).

Retiring a repository follows [`G01 §5.13`](https://github.com/Irvantri-Standards/standards-design/blob/main/01_Standards/G_Processes-and-Delivery/G01_Change-Workflow-and-Roles.md) (`v8.1.0`).
