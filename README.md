# standards-hub

The home for anything that applies across all Irvantri Standards repositories. Something used by only one repository belongs in that repository.

## What is here

| Item | Purpose | Used by |
| --- | --- | --- |
| [`neutrality-verify.yml`](.github/workflows/neutrality-verify.yml) | Reusable workflow that scans a pull request for platform dependencies. The trust manifest in `standards-design` sets the mode | `standards-design`, `standards-array-framework`, `standards-pageworks` |
| [`edition-watch.yml`](.github/workflows/edition-watch.yml) | Reusable workflow that reports repositories whose recorded edition of a standard is behind the approved one. It covers the active repositories listed in `standards-design` and returns a report to its caller | `standards-design` |

## How it is used

Other repositories call a workflow at a full commit SHA, never at a branch. Both workflows have read-only access to contents (`contents: read`) and use no secrets.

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

## Upgrade or roll back

A change here reaches a repository only when that repository updates its pin.

1. Merge the change here and note the full SHA of the merge commit on `main`.
2. For `neutrality-verify.yml` only, the Repository Owner adds that SHA to the App's accepted commits and keeps the previous one there during the move. The App refuses a commit it does not list. See the [App's setup notes](https://github.com/Irvantri-Standards/standards-design/blob/main/08_Tools/platform-neutrality/tier-a2-invocation-verifier.md).
3. In each calling repository, open a pull request that changes the SHA and its comment. Move one repository at a time.

To roll back, open a pull request in the calling repository that restores the previous SHA. For `neutrality-verify.yml`, the App must still accept that commit, and the repository's entry in the trust manifest must not have changed since. Nothing needs to be reverted here first.

## Rulesets

| Ruleset | Applies to | What it does |
| --- | --- | --- |
| [`Protect main`](https://github.com/Irvantri-Standards/standards-hub/rules/30508853) | `main` | Requires a pull request with squash merge, and blocks force pushes and deletion |
| [`enforcing-test`](https://github.com/Irvantri-Standards/standards-hub/rules/30486934) | `enforcing-test` | Requires the `standards-neutrality` App check, for rehearsals only |

The App check is not required on this repository's `main`.

## Where the rules live

The standards, the neutrality checker, its policies and the trust manifest are in [standards-design](https://github.com/Irvantri-Standards/standards-design). The check runs in enforcing mode under [REC-A04-113](https://github.com/Irvantri-Standards/standards-design/blob/main/05_Records/REC-A04-113_Enforcing-Neutrality-Mode-Decision.md). Work on it is tracked in the [issues of standards-design](https://github.com/Irvantri-Standards/standards-design/issues).

Retiring a repository follows [`G01 §5.13`](https://github.com/Irvantri-Standards/standards-design/blob/main/01_Standards/G_Processes-and-Delivery/G01_Change-Workflow-and-Roles.md) (`v8.1.0`).
