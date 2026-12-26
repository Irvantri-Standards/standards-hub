---
name: Task
about: One concern, ready for any agent or human to pick up
labels: []
---
<!-- From TPL-G01-02 (G01 v8.0). Replace every <placeholder>. Name the repositories that call a workflow or copy a script you want to change. -->

**Objective** (1–2 sentences):

**Context** (files, symbols, root cause if known):

**Scope** — may change: · may create: · must not touch:

**Environment and boundary** (where applicable): <operations, supported environments, shared and adapter paths, dependency rationale, alternatives and decision reference>

**Acceptance criteria**
- [ ] For each optional capability, specify measurable results with and without it, including a safe stop where necessary and evidence for each environment.
- [ ]

**Risk class:** R0 / R1 / R2 — add the matching `risk:` label
- R0: docs, copy, comments, test-only changes
- R1: ordinary code changes
- R2: any path in `.github/CODEOWNERS`, dependencies, CI, storage, file import/parsing, `AGENTS.md` rules
**Required operations** (for the complete outcome; no platform is named): READ / EDIT / EXEC / GIT / GH / CI / PREVIEW / WEB / INT, with a qualifier where the task needs one (for example `EXEC:delegated`, `CI:github-actions:dispatch`); acceptable modes (direct / delegated / assisted); formal assurance required, if any
**Related ADRs:**
