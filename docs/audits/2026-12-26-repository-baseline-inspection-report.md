---
template: TPL-G03-01
governed_by: G03 (v1.3.0)
inspection_id: HUB-INSP-20261226-01
activity: Inspection
subject_type: Repository
subject_profile: repository
date: "2026-12-26"
status: Closed
inspected_ref: "bf5c87da91400cd59a971bef17b3f838bed139f1"
inspector: Claude (Code / Web)
inspection_reviewer: Claude (Code / Web), by recorded self-re-review
approver: Repository Owner
cadence: Semi-annually
next_review: "2027-06-26"
release_recommendation: Proceed with conditions
draft_pilot: false
---

# Standards Hub Repository Baseline — Inspection Report

**Outcome on 2026-12-26:** all seven observations are settled. F01, F05, F06 and F07 are closed, and the Repository Owner accepted F02, F03 and F04 as recorded risks. Section 9 has the evidence. Everything else describes the state at the inspected commit.

**Result:** the technical controls work, and nothing blocks use of this repository. Seven observations are open: one missing protection, three points of early history, two gaps in `AGENTS.md` and one missing document.

**Independence:** the inspector wrote much of what is inspected here, in the same session. The Repository Owner has not ordered an independent review. No finding was closed when this report was issued, and closing one that the inspector fixes needs the Repository Owner's confirmation (`G03 (v1.3.0) §5.7.5`).

## 1. Metadata

| Field | Value |
| :--- | :--- |
| **Inspection ID** | `HUB-INSP-20261226-01` |
| **Activity** | `Inspection` |
| **Subject Profile** | `Repository-Backed` |
| **Subject Type** | `Repository` |
| **Subjects** | `Irvantri-Standards/standards-hub`, `main` at [`bf5c87d`](https://github.com/Irvantri-Standards/standards-hub/tree/bf5c87da91400cd59a971bef17b3f838bed139f1) |
| **Date** | `2026-12-26` |
| **Status** | `Closed` |
| **Inspected commit / version** | `bf5c87da91400cd59a971bef17b3f838bed139f1` |
| **Inspector** | Claude (Code / Web) |
| **Inspection Reviewer** | Claude (Code / Web), by the self-re-review recorded in section 2 (`G03 (v1.3.0) §5.7.6`) |
| **Approver** | Repository Owner |
| **Inspection cadence** | `Semi-annually`, chosen by the Repository Owner on 2026-12-26 |
| **Next review** | `2027-06-26` |
| **Draft pilot** | `false` |
| **Scope in** | All 33 tracked files; the rulesets, merge settings, secret scanning settings and labels; all issues; all pull requests into `main`; the check runs on `main` |
| **Scope out** | The branch `enforcing-test` and pull requests into it; the `standards-neutrality` App and its Cloudflare Worker; the checker and policies in Standards Design; the repositories that call the workflows here; issues #1 to #12, which were opened before the adoption (#14, merged at 2026-12-25T17:20:42Z) |

## 2. Method

* **Subjects inspected:** as in “Scope in”, at the commit above
* **Applicable environments:** Linux with Python 3.12.3, Node 22.24.0 and Git 2.43.0; GitHub-hosted `ubuntu-24.04` for the check runs
* **Interfaces and states:** the check command, the pinned neutrality scan, and settings as the GitHub REST API reports them
* **Samples and fixtures:** exhaustive for files, issues and pull requests in scope
* **Tools and versions:** `ruff 0.17.8`, `mypy 2.5.0`, `scripts/verify.py` and the 27 tests at the inspected commit; neutrality checker `3b139602bc7803a298740833e1b254ba05e54a0f`
* **Sampling strategy and limitations:** three things could not be read with the available access: secret scanning alerts, the ruleset's bypass history, and the Actions permissions. The last rest on the report of ChatGPT (Work) in [#26](https://github.com/Irvantri-Standards/standards-hub/issues/26)
* **Evaluator expertise:** repository governance and CI. No users took part
* **Profile clauses marked N/A:** `G02` and the deployed-app clauses of `G01`, `H01` and `H02`, because nothing is deployed; `G01 (v8.1.0) §5.13`, because no retirement exists
* **Per-batch execution and attribution (multi-platform or delegated CI):** not applicable; one platform, with CI runs read as evidence
* **Restricted / off-repository evidence handles:** none
* **Self-re-review:** a second pass compared each finding with its clause and its source again. It corrected three points in the draft: issue #12 was opened before the adoption and is no finding; ten pull requests, not nine, touch R2 paths; and F03 now says that #13 was merged before the adoption

## 3. Criteria Catalog

| Criterion source | Version | Normative status | Scope of application |
| :--- | :--- | :--- | :--- |
| `G01` | `v8.1.0` | `Approved` | Workflow, roles, risk classes, records, `AGENTS.md`, neutrality content |
| `G03` | `v1.3.0` | `Approved` | This inspection and the cadence |
| `H01` | `v3.1.0` | `Approved` | Ruleset, settings, checks, workflows, neutrality enforcement |
| `H02` | `v4.1.0` | `Approved` | Identity, credentials, approvals, restricted actions, secret scanning |

The Conformance Dates are `2027-03-05` (`G01`, `H01`, `H02`) and `2027-03-07` (`G03`). Until then a deviation from these standards is not a non-conformity under `A04`, so this report records observations.

## 4. Summary

| Priority | Count |
| :--- | ---: |
| `Blocking` | `0` |
| `Required` | `6` |
| `Advisory` | `1` |

| Defect Class | Count |
| :--- | ---: |
| `General` | `7` |

**Classification:** Non-conformities `0` · Observations `7`

**Release / promotion recommendation:** `Proceed with conditions`

| Area | Result at the inspected commit |
| :--- | :--- |
| Check command | Pass: Ruff, mypy, `verify.py` and 27 of 27 tests |
| Checks on `main` | `verify` passed on all six commits since it was added |
| Neutrality scan | Complete: 33 of 33 paths scanned, none blocking, 6 for review. A deliberate finding was blocked in [#34](https://github.com/Irvantri-Standards/standards-hub/pull/34) |
| `main` ruleset | Active: pull request, squash only, `verify`, up-to-date branch, no force push or deletion, no bypass actor. See F01 |
| Settings | Squash is the only merge method, branches are deleted after merge, secret scanning and push protection are on |
| Workflows | Read-only permissions, every action pinned to a full commit, a timeout on every job with steps, no secrets |
| R2 pull requests | All ten record a self-re-review, a status and the use of Untrusted Input. Nine link a confirmation posted before the pull request was opened. #22 was pushed before `tests/` became an R2 path and says so |
| Agent merges | All seven have an authorization recorded before the merge. See F03 |
| Decision Records | Four, all indexed and in the required form |

## 5. Findings

### 5.1 Full Finding Records (Blocking, Required, and Non-Conformities)

#### HUB-INSP-20261226-F01 — The neutrality check is not required on `main`

| Field | Value |
| :--- | :--- |
| **Finding ID** | `HUB-INSP-20261226-F01` |
| **Affected Item** | Ruleset `Protect main` (`30508853`); Project Profile in `AGENTS.md` |
| **Violated Clause / Check ID** | `—` for an observation; it concerns `H01 (v3.1.0) §5.10.7` item 1 and check `H01-C14` |
| **Severity** | `—` |
| **Classification** | `Observation` |
| **Priority** | `Required` |
| **Defect Class** | `General` |
| **Evidence Grade** | `Measured` |
| **Assigned Owner** | Repository Owner |
| **Due Date** | `2027-03-05` |
| **Status** | `Closed` |
| **Inspection ID & Scope Reference** | `HUB-INSP-20261226-01` — Rulesets `30508853` and `30486934`, and `AGENTS.md` at `bf5c87d`. |
| **Protected / Finalized Area** | `No` |
| **Remediation PR** | [#38](https://github.com/Irvantri-Standards/standards-hub/pull/38) and ruleset [`30549094`](https://github.com/Irvantri-Standards/standards-hub/rules/30549094) |
| **Closure Evidence** | [confirmed evidence](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088846822) |
| **Automation Gap** | No — a ruleset is a repository setting that the read-only `verify` job cannot read |

**Observed behavior.** The App check `standards-neutrality` reports on pull requests, but no ruleset that targets `main` requires it, so a failed scan does not block a merge. The Project Profile names the check but not its App.

**Evidence — Result.** `30508853` requires one check, `verify`. The only ruleset that requires `standards-neutrality` is `30486934`, which targets `enforcing-test`.

**Evidence — Method.** GitHub REST API, read on 2026-12-26 with the `gh` command-line tool.

**Evidence — Subject.** Rulesets `30508853` and `30486934`, and `AGENTS.md` at `bf5c87d`.

**Reproduction.** Read both rulesets through the API and compare their conditions and required checks.

**Recommended fix.** The Repository Owner requires `standards-neutrality` with its App (ID `6388447`) as the source on `main`. Then record the App in the Project Profile.

#### HUB-INSP-20261226-F02 — One approval was used for several settings changes

| Field | Value |
| :--- | :--- |
| **Finding ID** | `HUB-INSP-20261226-F02` |
| **Affected Item** | Repository settings changed on 2026-12-25, recorded on [#26](https://github.com/Irvantri-Standards/standards-hub/issues/26) |
| **Violated Clause / Check ID** | `—` for an observation; it concerns `H02 (v4.1.0) §5.8.2` and check `H02-C8` |
| **Severity** | `—` |
| **Classification** | `Observation` |
| **Priority** | `Required` |
| **Defect Class** | `General` |
| **Evidence Grade** | `Measured` |
| **Assigned Owner** | Repository Owner |
| **Due Date** | `2027-03-05` |
| **Status** | `Accepted Risk` |
| **Inspection ID & Scope Reference** | `HUB-INSP-20261226-01` — Comments on [#26](https://github.com/Irvantri-Standards/standards-hub/issues/26), 2026-12-25. |
| **Protected / Finalized Area** | `No` |
| **Remediation PR** | `—` (history cannot be changed) |
| **Closure Evidence** | [Repository Owner's decision](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088834183) |
| **Automation Gap** | No — it needs a reading of what an approval covers |

**Observed behavior.** The records for turning on secret scanning with push protection (A3) and for the Actions permission (A4) quote the same sentence of the Repository Owner. The clause allows one action for each authorization. Every change strengthened protection, was approved by the Repository Owner in advance and is recorded.

**Evidence — Result.** The comments of [20:24:19Z](https://github.com/Irvantri-Standards/standards-hub/issues/26#issuecomment-8075641949) and [20:26:51Z](https://github.com/Irvantri-Standards/standards-hub/issues/26#issuecomment-8075690532) both quote “For all. Complete the handoff end to end without asking my authorization again.”

**Evidence — Method.** Reading of all comments on the issue.

**Evidence — Subject.** Comments on [#26](https://github.com/Irvantri-Standards/standards-hub/issues/26), 2026-12-25.

**Reproduction.** Open [#26](https://github.com/Irvantri-Standards/standards-hub/issues/26) and compare the quoted words in the authorization comments for A3 and A4.

**Recommended fix.** Accept as a recorded risk; history cannot be changed. Give one authorization for each later settings change.

#### HUB-INSP-20261226-F03 — Two pull requests were merged by an agent before the ruleset was complete

| Field | Value |
| :--- | :--- |
| **Finding ID** | `HUB-INSP-20261226-F03` |
| **Affected Item** | [#13](https://github.com/Irvantri-Standards/standards-hub/pull/13) and [#22](https://github.com/Irvantri-Standards/standards-hub/pull/22) |
| **Violated Clause / Check ID** | `—` for an observation; it concerns `G01 (v8.1.0) §5.1.3` and check `G01-C1` |
| **Severity** | `—` |
| **Classification** | `Observation` |
| **Priority** | `Required` |
| **Defect Class** | `General` |
| **Evidence Grade** | `Measured` |
| **Assigned Owner** | Repository Owner |
| **Due Date** | `2027-03-05` |
| **Status** | `Accepted Risk` |
| **Inspection ID & Scope Reference** | `HUB-INSP-20261226-01` — [#13](https://github.com/Irvantri-Standards/standards-hub/pull/13), [#22](https://github.com/Irvantri-Standards/standards-hub/pull/22) and ruleset `30508853`. |
| **Protected / Finalized Area** | `No` |
| **Remediation PR** | `—` (history cannot be changed) |
| **Closure Evidence** | [Repository Owner's decision](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088834183) |
| **Automation Gap** | No — the ruleset now prevents a repeat, and past merges cannot be tested |

**Observed behavior.** An agent may merge only while the `main` ruleset required by `H01` is active. Both merges came earlier; #13 also came two minutes before the adoption. Both have the Repository Owner's authorization. #22 discloses the exception and that no waiver was logged; #13 does not mention it.

**Evidence — Result.** #13 was merged at 2026-12-25T17:18:17Z; the ruleset was created at 17:23:35Z. #22 was merged at 19:36:49Z; the ruleset first required `verify` at 20:20:03Z.

**Evidence — Method.** GitHub REST API, read on 2026-12-26 with the `gh` command-line tool.

**Evidence — Subject.** [#13](https://github.com/Irvantri-Standards/standards-hub/pull/13), [#22](https://github.com/Irvantri-Standards/standards-hub/pull/22) and ruleset `30508853`.

**Reproduction.** Compare the merge times and the comments on both pull requests with `created_at` and `updated_at` of the ruleset.

**Recommended fix.** Accept as a recorded risk. The ruleset now requires `verify` and an up-to-date branch and has no bypass actor.

#### HUB-INSP-20261226-F04 — One pull request was merged with a merge commit

| Field | Value |
| :--- | :--- |
| **Finding ID** | `HUB-INSP-20261226-F04` |
| **Affected Item** | [#14](https://github.com/Irvantri-Standards/standards-hub/pull/14) |
| **Violated Clause / Check ID** | `—` for an observation; it concerns `G01 (v8.1.0) §5.6.3` and check `G01-C6` |
| **Severity** | `—` |
| **Classification** | `Observation` |
| **Priority** | `Required` |
| **Defect Class** | `General` |
| **Evidence Grade** | `Measured` |
| **Assigned Owner** | Repository Owner |
| **Due Date** | `2027-03-05` |
| **Status** | `Accepted Risk` |
| **Inspection ID & Scope Reference** | `HUB-INSP-20261226-01` — `main` at `bf5c87d`. |
| **Protected / Finalized Area** | `No` |
| **Remediation PR** | `—` (history cannot be changed) |
| **Closure Evidence** | [Repository Owner's decision](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088834183) |
| **Automation Gap** | No — the ruleset and the settings now allow squash merging only |

**Observed behavior.** #14, the pull request that adopted the standards, was merged with a merge commit instead of a squash.

**Evidence — Result.** `main` contains one merge commit, `ceb4618`, for #14.

**Evidence — Method.** `git log --merges`, Git 2.43.0.

**Evidence — Subject.** `main` at `bf5c87d`.

**Reproduction.** Run `git log --merges bf5c87d`.

**Recommended fix.** Accept as a recorded risk, because `main` is never rewritten.

#### HUB-INSP-20261226-F05 — The session rule leaves out two required points

| Field | Value |
| :--- | :--- |
| **Finding ID** | `HUB-INSP-20261226-F05` |
| **Affected Item** | `AGENTS.md`, section 2, “Sessions” |
| **Violated Clause / Check ID** | `—` for an observation; it concerns `G01 (v8.1.0) §5.10.6` and check `G01-C13` |
| **Severity** | `—` |
| **Classification** | `Observation` |
| **Priority** | `Required` |
| **Defect Class** | `General` |
| **Evidence Grade** | `Measured` |
| **Assigned Owner** | Claude (Code / Web) |
| **Due Date** | `2027-03-05` |
| **Status** | `Closed` |
| **Inspection ID & Scope Reference** | `HUB-INSP-20261226-01` — `AGENTS.md` at `bf5c87d`. |
| **Protected / Finalized Area** | `No` |
| **Remediation PR** | [#38](https://github.com/Irvantri-Standards/standards-hub/pull/38) |
| **Closure Evidence** | [confirmed evidence](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088846822) |
| **Automation Gap** | Yes — check `session-rule`, workflow `ci.yml`, fails when `AGENTS.md` does not mention the full context window and `90%` |

**Observed behavior.** The rule covers one issue for each session, compaction at a boundary, checking again afterwards, and Untrusted Input. It does not state the use of the full context window or the manual checkpoint at `90%`.

**Evidence — Result.** No match for `90%` or for the context window in `AGENTS.md`.

**Evidence — Method.** Text search with `git grep`, Git 2.43.0.

**Evidence — Subject.** `AGENTS.md` at `bf5c87d`.

**Reproduction.** Run `git grep -n -e '90%' -e 'context window' bf5c87d -- AGENTS.md`.

**Recommended fix.** Add both points to the rule and a check with a failing test to `scripts/verify.py`.

#### HUB-INSP-20261226-F06 — A platform that contributed has no row in the platform table

| Field | Value |
| :--- | :--- |
| **Finding ID** | `HUB-INSP-20261226-F06` |
| **Affected Item** | `AGENTS.md`, “Platforms” |
| **Violated Clause / Check ID** | `—` for an observation; it concerns `G01 (v8.1.0) §5.2.5` and check `G01-C2` |
| **Severity** | `—` |
| **Classification** | `Observation` |
| **Priority** | `Required` |
| **Defect Class** | `General` |
| **Evidence Grade** | `Measured` |
| **Assigned Owner** | Claude (Code / Web) |
| **Due Date** | `2027-03-05` |
| **Status** | `Closed` |
| **Inspection ID & Scope Reference** | `HUB-INSP-20261226-01` — `AGENTS.md` at `bf5c87d` and [#28](https://github.com/Irvantri-Standards/standards-hub/pull/28). |
| **Protected / Finalized Area** | `No` |
| **Remediation PR** | [#38](https://github.com/Irvantri-Standards/standards-hub/pull/38) |
| **Closure Evidence** | [confirmed evidence](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088846822) |
| **Automation Gap** | No — pull request text is not part of the checkout that `verify` reads |

**Observed behavior.** ChatGPT (Work) changed the settings of this repository, and #28 names it as a contributing platform. The table lists only Antigravity and Claude (Code / Web).

**Evidence — Result.** Two rows, none for ChatGPT.

**Evidence — Method.** Reading of the table and of the pull request texts.

**Evidence — Subject.** `AGENTS.md` at `bf5c87d` and [#28](https://github.com/Irvantri-Standards/standards-hub/pull/28).

**Reproduction.** Compare the platforms named in pull request texts with the table.

**Recommended fix.** Add a row for `ChatGPT (Work)` with the operations it showed here, and state that the credentials approach still holds (`H02 (v4.1.0) §5.2.6`).

### 5.2 Advisory Observations Summary (Optional Compact Table)

| Finding ID | Affected Item | Defect Class | Evidence Grade | Assigned Owner | Due Date | Status | Summary |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `HUB-INSP-20261226-F07` | Repository root | `General` | `Measured` | Claude (Code / Web) | `2027-03-05` | `Closed` | There was no architecture document and no recorded reason for leaving it out (`G01 (v8.1.0) §5.8.11`, a recommendation) |

## 6. Protected & Finalized Areas

| Finding ID | Item | Authorization required | Protected-Area Authorization reference | Status |
| :--- | :--- | :--- | :--- | :--- |
| None | This repository declares no protected or finalized area | `No` | `N/A` | `—` |

## 7. Remediation Plan

| PR / Task | Closes findings | Risk Class | Protected-Area Authorization | Manual verification | Acceptance criteria |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Repository Owner: ruleset for `standards-neutrality` | F01 | `N/A` | `No` | Read the ruleset through the API | A ruleset that targets `main` requires the check from App `6388447`, and the profile records the App |
| Repository Owner: decision on the recorded history | F02, F03, F04 | `N/A` | `No` | `N/A` | A signed `Accepted Risk` for each, or a further task |
| `docs/36-session-rule-and-platforms` | F05, F06 | `R2` | `No` | `N/A` | The rule states both points, a check fails without them, and the table has the row |
| `docs/36-architecture` | F07 | `R0` | `No` | `N/A` | The document describes the parts and how data flows between repositories, at directory level |
| `standards-design`: register the cadence and this baseline | None; completes `G03 (v1.3.0) §5.2.3` and `§5.8.4` | `R2` | `No` | `N/A` | The inspection manifest and the register name this report |

All work is tracked in [#36](https://github.com/Irvantri-Standards/standards-hub/issues/36).

## 8. Automation Gaps

| Finding ID | Machine-detectable | Proposed check ID | Target workflow | Pass/fail criterion | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `HUB-INSP-20261226-F05` | `Yes` | `session-rule` | `ci.yml` (`verify`) | Fails when `AGENTS.md` does not mention the full context window and `90%` | `Implemented` in [#38](https://github.com/Irvantri-Standards/standards-hub/pull/38) |
| `HUB-INSP-20261226-F07` | `Yes` | The link check of `verify`, which existed before | `ci.yml` (`verify`) | Fails when the README links to a missing `ARCHITECTURE.md` | `Implemented` with [#39](https://github.com/Irvantri-Standards/standards-hub/pull/39) |
| `HUB-INSP-20261226-F01`, `F02`, `F03`, `F04`, `F06` | `No` — settings, approvals, history, labels and pull request texts are outside the checkout that `verify` reads | `—` | `N/A` | `—` | `—` |

## 9. Closure Log

| Finding ID | Status | Closed on | Closure evidence | Confirmed by |
| :--- | :--- | :--- | :--- | :--- |
| `HUB-INSP-20261226-F01` | `Closed` | `2026-12-26` | [confirmed evidence](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088846822), [#38](https://github.com/Irvantri-Standards/standards-hub/pull/38) and ruleset [`30549094`](https://github.com/Irvantri-Standards/standards-hub/rules/30549094) | Repository Owner |
| `HUB-INSP-20261226-F02` | `Accepted Risk` | `—` | [Repository Owner's decision](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088834183) | Repository Owner |
| `HUB-INSP-20261226-F03` | `Accepted Risk` | `—` | [Repository Owner's decision](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088834183) | Repository Owner |
| `HUB-INSP-20261226-F04` | `Accepted Risk` | `—` | [Repository Owner's decision](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088834183) | Repository Owner |
| `HUB-INSP-20261226-F05` | `Closed` | `2026-12-26` | [confirmed evidence](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088846822), [#38](https://github.com/Irvantri-Standards/standards-hub/pull/38) | Repository Owner |
| `HUB-INSP-20261226-F06` | `Closed` | `2026-12-26` | [confirmed evidence](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088846822), [#38](https://github.com/Irvantri-Standards/standards-hub/pull/38) | Repository Owner |
| `HUB-INSP-20261226-F07` | `Closed` | `2026-12-26` | [confirmed evidence](https://github.com/Irvantri-Standards/standards-hub/issues/36#issuecomment-8088846822), [#39](https://github.com/Irvantri-Standards/standards-hub/pull/39) | Repository Owner |

## 10. Review Date

**Next review:** `2027-06-26` — declared semi-annual cadence, or within 15 business days of an event trigger (`G03 (v1.3.0) §5.2.1`).
