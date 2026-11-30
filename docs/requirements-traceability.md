# Requirements traceability D1–D50

Evidence date: 2026-11-30. Branch: feature/framework-v1.
Status values: **Documented** (policy text only), **Partial** (some tooling), **Not started**.
No requirement is marked complete: no independent review has occurred, and nothing is merged or deployed.

Test evidence available today (`tests/test_adf.py`, 6 tests, all pass):
T1 `test_check_clean`, T2 `test_one_spec_per_role`, T3 `test_specs_only_known_fields_and_no_write_for_reviewers`, T4 `test_install_sync_status_and_scope`, T5 `test_codex_output`, T6 `test_no_secrets_in_repo`.
Also: `kirocrew agent validate agents/specs` → 0 problems (manual, not a repo test).

## D1–D20 (policies/development-policy-v2.md)

The policy file lists 10 bullets (B1–B10) and does not label which bullet holds which D number. The mapping below is by bullet, not by D number. The D1–D20 numbering needs owner confirmation; I did not guess it.

| ID | Status | Note |
|---|---|---|
| D1–D20 | Unmapped | Each ID falls in one of B1–B10 below. Owner to supply ID-to-bullet list. |

| Bullet | Requirement | Status | Implementation files | Test evidence | Remaining work |
|---|---|---|---|---|---|
| B1 | Auto-select approved Trello tasks; skip blocked, document blockers | Documented | `policies/development-policy-v2.md`, `workflows/development.md` | None | Trello integration is unverified. Task-selector design. |
| B2 | Fix minor bugs and bounded enhancements; escalate scope/API/permission/spend | Documented | policy, `AGENTS.md` | None | Escalation checklist in templates. |
| B3 | Push feature branches; no auto-merge; PR deferred by default | Partial | `AGENTS.md`, `workflows/development.md` | Branch pushed manually; no automated check | Guard script that refuses protected-branch pushes. |
| B4 | Independent review and real test evidence before completion | Partial | `agents/specs/adf-reviewer.json`, `adf-qa.json`, `templates/handover.md` | T3 (reviewer has no write tool) | Review-evidence gate. Review has not occurred. |
| B5 | Update Trello, docs, handovers; separate implemented/reviewed/merged/deployed | Partial | `templates/handover.md`, `docs/handovers/` | None | Handover lint for the status field. |
| B6 | Parallel agents use worktrees and reservations | Not started | `workflows/development.md` (text) | None | Reservation store, worktree helper. |
| B7 | Dev deploys only to approved environments; no prod, spend or destructive ops | Documented | policy, `agents/specs/adf-devops.json` (read-leaning allowedTools) | None | Environment allowlist. |
| B8 | Record security issues and tech debt; stand-ups; no secrets | Partial | `templates/standup.md` | T6 (no secret markers in repo) | Debt register. Report generator. |
| B9 | Agent instruction changes need human approval; share configs | Partial | `agents/specs/` in git | T4 (install touches only `adf-*`) | Approval gate on spec changes (CODEOWNERS or similar). |
| B10 | Native Kiro config unverified; no claim of auto-execution | Partial | `adapters/kiro/README.md` | `kirocrew agent validate` 0 problems | Native orchestration still unverified. |

## D21–D35 (policies/agent-coordination-policy.md)

| ID | Requirement | Status | Implementation files | Test evidence | Remaining work |
|---|---|---|---|---|---|
| D21 | Resume unfinished work from durable handovers | Partial | `templates/handover.md`, `docs/handovers/` | None | Resume checker (branch, commit, tree, tests). |
| D22 | Prioritise by dependencies and value | Documented | `agents/specs/adf-project-manager.json` | T2 (spec exists) | Task backlog format and ranking rule. |
| D23 | Assign by specialisation | Partial | `agents/roles.md`, `agents/specs/` | T2, T3 | Role-to-task routing table. |
| D24 | Central task reservation; isolated worktrees | Not started | none | None | Reservation file/lock. Worktree helper. |
| D25 | Versioned development memory in GitHub; no credentials | Partial | `docs/handovers/` | T6 | Memory layout and redaction check. |
| D26 | Reusable validated solutions in GitHub | Not started | none | None | `solutions/` format and validation. |
| D27 | Auto-update stale docs; approval for big deletions | Not started | none | None | Staleness check. Deletion-size guard. |
| D28 | Provider switch on usage limit only if supported and authorised | Documented | `adapters/README.md` | None | Not implemented. Needs validated adapters and owner authorisation. |
| D29 | Optional JC Lab Ollama adapter | Not started | `adapters/README.md` (note) | None | Connectivity, data handling, quality validation. |
| D30 | Track token/cost metrics; unknown if unavailable | Partial | `templates/handover.md`, `templates/standup.md` (fields) | None | Metric source not verified. |
| D31 | Route simple tasks to cheaper models within budget | Not started | none | None | Model routing rule. Kiro spec `model` field exists; routing unverified. |
| D32 | Recover interrupted sessions; verify state first | Partial | handover template | None | Same as D21. |
| D33 | Central activity log with evidence; redact secrets | Not started | none | None | Log schema and writer. |
| D34 | Escalate only when needed; continue unrelated work | Documented | `AGENTS.md` | None | Blocker register format. |
| D35 | Daily progress report | Partial | `templates/standup.md` | None | Generator. Schedule and channel pending owner. |

## D36–D50 (policies/quality-security-policy.md)

| ID | Requirement | Status | Implementation files | Test evidence | Remaining work |
|---|---|---|---|---|---|
| D36 | Scan dependencies/changes for vulnerabilities | Not started | none | None | Pick scanner per repo. |
| D37 | Scan for secrets; never commit | Partial | `scripts/adf.py` (marker check) | T6 (4 marker strings only) | Real secret scanner and pre-commit hook. |
| D38 | Tests for new functionality | Partial | `tests/test_adf.py` | T1–T6 | Coverage not measured. |
| D39 | API compatibility checks; breaking changes need approval | Not started | none | None | Per-repo contract tests. |
| D40 | Review AWS cost estimates | Not started | `agents/specs/adf-devops.json` (role) | None | Cost review checklist. |
| D41 | Update architecture diagrams on boundary change | Not started | none | None | Diagram location and trigger. |
| D42 | Versioned central API contract registry | Not started | none | None | Registry format. |
| D43 | Responsive frontend tests | Not started | none | None | Baselines and tooling not agreed. |
| D44 | Accessibility tests | Not started | none | None | Same. |
| D45 | Performance regression tests | Not started | none | None | Same. |
| D46 | Rollback instructions | Partial | `docs/install-rollback-macos.md` (framework only) | Manual dry run required | Per-project rollback template. |
| D47 | Release notes from verified changes | Not started | none | None | Generator. |
| D48 | Privacy and tenant-isolation review with negative authorisation tests | Partial | `adf-reviewer`, `adf-qa` role text | None | Review checklist; tests live in project repos. |
| D49 | Agents may challenge with evidence; block until resolved | Partial | `adf-reviewer.json` prompt | None | Findings log format. |
| D50 | Require real test and review evidence; distinguish states | Partial | `templates/handover.md`, `AGENTS.md` | None | Handover lint. Review evidence is absent today. |

## Counts
Of D21–D50 (30 rows, counted from the tables): Documented 3, Partial 12, Not started 15. No row is Complete. D1–D20 are unmapped to IDs pending owner input.
