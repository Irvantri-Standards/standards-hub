# standards-hub

The home for anything that applies across all Irvantri Standards repositories. Something used by only one repository belongs in that repository.

## What is here

| Item | Purpose | Used by |
| --- | --- | --- |
| [`neutrality-verify.yml`](.github/workflows/neutrality-verify.yml) | Reusable workflow that scans a pull request for platform dependencies. The trust manifest in `standards-design` sets the mode | `standards-design`, `standards-array-framework`, `standards-pageworks` |
| [`edition-watch.yml`](.github/workflows/edition-watch.yml) | Reusable workflow that reports repositories whose recorded edition of a standard is behind the approved one. It covers the active repositories listed in `standards-design` and returns a report to its caller | `standards-design` |

## How it is used

- Other repositories call a workflow at a full commit SHA, never at a branch. A change here reaches a repository only when that repository updates its pin.
- Shared workflows have read-only access to contents and use no secrets.

## Where the rules live

The standards, the neutrality checker, its policies and the trust manifest are in [standards-design](https://github.com/Irvantri-Standards/standards-design). The check runs in enforcing mode under [REC-A04-113](https://github.com/Irvantri-Standards/standards-design/blob/main/05_Records/REC-A04-113_Enforcing-Neutrality-Mode-Decision.md). Work on it is tracked in the [issues of standards-design](https://github.com/Irvantri-Standards/standards-design/issues).
