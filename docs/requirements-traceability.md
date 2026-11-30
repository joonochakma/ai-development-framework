# Requirements traceability D1–D50

Evidence date: 2026-11-30. Branch: feature/framework-v1. D1–D20 numbering confirmed by the product owner on 2026-11-30.
Status values: **Implemented (unreviewed)** = code and passing tests exist, no independent review yet. **Partial**, **Documented** (policy text only), **Not started**, **Blocked**.
No requirement is Complete: that needs independent review by a separate session, and nothing is merged or deployed.
Test evidence is from `python3 -m unittest discover tests`. Manual: `kirocrew agent validate agents/specs` (0 problems).

## D1–D20
| ID | Requirement | Status | Implementation files | Test evidence | Remaining work |
|---|---|---|---|---|---|
| D1 | Automatically select the next approved Trello task | Blocked (Trello unverified) | `scripts/adf_coord.py` reservations carry a free-text `source` so any task provider can plug in | None for selection | Validate Trello access and capabilities. Define provider interface. No Trello code by owner decision. |
| D2 | Continue without repeated prompting | Documented | `AGENTS.md`, `workflows/development.md` | None | No automation loop exists. |
| D3 | Independently fix minor bugs | Documented | `policies/development-policy-v2.md` | None | Definition of 'minor' as a checklist. |
| D4 | Minor enhancements within defined limits | Documented | same | None | Limits as a checklist. |
| D5 | Automatically commit changes | Documented | `AGENTS.md`, workflow | None | No commit tooling. Agents commit by hand today. |
| D6 | Push feature branches | Documented | workflow | None | Guard against protected-branch pushes. |
| D7 | Create PRs only when project policy permits (default off) | Documented | policy v2; owner decision 2026-11-30: off by default, off for this project | None | No PR code exists by design. Add a project-policy flag if enabled later. |
| D8 | Never automatically merge PRs | Documented | `AGENTS.md` | None | Guard hook. Nothing merges today. |
| D9 | Require independent code review | Partial | `adf-reviewer.json`; validator blocks `reviewed`/`merged`/`deployed` without independent evidence | `test_reviewed_needs_independent_evidence` | Phase C separate-session review in progress; see review record. |
| D10 | Run tests and fix failures | Partial | workflow; `resume-check --run` | `tests/test_coord.py` Resume (`--run` pass/fail) | No repair loop. |
| D11 | Update Trello and documentation | Partial (docs); Blocked (Trello) | `docs/`, handovers | handover validator tests | Trello unverified. Doc-staleness check (D27). |
| D12 | Generate persistent handovers | Implemented (unreviewed) | `templates/handover.md`, `docs/handovers/`, `validate-handover` | `tests/test_coord.py` Handover | No generator; agents fill by hand. |
| D13 | Simultaneous agents with isolated worktrees | Partial | `reserve --worktree --branch --paths` | `tests/test_coord.py` Reservations | Worktree creation helper. Cross-machine store. |
| D14 | Skip blocked tasks and document blockers | Partial | activity log `note`; reservation release | None specific | Blocked-task state and skip logic. |
| D15 | Deploy to approved dev environments within limits | Documented | policy v2, `adf-devops.json` | None | Environment allowlist. No deployment done. |
| D16 | Never autonomously deploy to production | Documented | `AGENTS.md` | None | Guard. No deploy tooling exists. |
| D17 | Identify technical debt and security issues | Not started | none | None | Debt register and scan tooling. |
| D18 | Generate stand-up reports | Partial | `templates/standup.md` | None | Generator from activity log. |
| D19 | Propose agent instruction improvements for human approval | Documented | policy v2; specs in git | None | Approval gate (e.g. CODEOWNERS on `agents/`). |
| D20 | Share version-controlled agent configurations | Implemented (unreviewed) | `agents/specs/`, `scripts/adf.py` install/sync/rollback | `tests/test_adf.py` Install | Not installed anywhere yet by owner decision. |

## D21–D35
| ID | Requirement | Status | Implementation files | Test evidence | Remaining work |
|---|---|---|---|---|---|
| D21 | Resume unfinished work from durable handovers | Implemented (unreviewed) | `scripts/adf_coord.py` (`validate-handover`, `resume-check`), `templates/handover.md` | `tests/test_coord.py` Handover, Resume classes | Review. Real-session recovery drill. Handovers must carry a commit hash. |
| D22 | Prioritise by dependencies and value | Documented | `agents/specs/adf-project-manager.json` | T2 (spec exists) | Ranking rule not implemented; task selection needs a provider (D1). |
| D23 | Assign by specialisation | Partial | `agents/roles.md`, `agents/specs/` | `tests/test_adf.py` Specs | Role-to-task routing table. |
| D24 | Central task reservation; isolated worktrees | Partial | `scripts/adf_coord.py` (`reserve`, `renew`, `release`, `recover`; branch, worktree and path conflict checks) | `tests/test_coord.py` Reservations (concurrent one-winner, expiry, recovery) | Worktree creation helper. Reservation store is local to one machine, not central. |
| D25 | Versioned development memory in GitHub; no credentials | Partial | `docs/handovers/`, `scripts/adf_coord.py` redaction | `tests/test_coord.py` Log; `test_no_secrets_in_repo` | Memory layout; central GitHub store. |
| D26 | Reusable validated solutions in GitHub | Not started | none | None | `solutions/` format and validation. |
| D27 | Auto-update stale docs; approval for big deletions | Not started | none | None | Staleness check. Deletion-size guard. |
| D28 | Provider switch on usage limit only if supported and authorised | Documented | `adapters/README.md` | None | Not implemented. Needs validated adapters and owner authorisation. |
| D29 | Optional JC Lab Ollama adapter | Not started | `adapters/README.md` (note) | None | Connectivity, data handling, quality validation. |
| D30 | Track token/cost metrics; unknown if unavailable | Partial | `templates/handover.md`, `templates/standup.md` (fields) | None | Metric source not verified. |
| D31 | Route simple tasks to cheaper models within budget | Not started | none | None | Model routing rule. Kiro spec `model` field exists; routing unverified. |
| D32 | Recover interrupted sessions; verify state first | Implemented (unreviewed) | same as D21 | same as D21 | Same as D21. |
| D33 | Central activity log with evidence; redact secrets | Partial | `scripts/adf_coord.py` (`log`, JSONL, secret redaction) | `tests/test_coord.py` Log (redaction, 40 concurrent appends) | Central (cross-machine) log; wire agents to call it; commit/test fields are caller-supplied, not verified. |
| D34 | Escalate only when needed; continue unrelated work | Partial | `scripts/adf_coord.py` activity log (blocker notes) | None specific | Blocker register format. |
| D35 | Daily progress report | Partial | `templates/standup.md` | None | Generator. Schedule and channel pending owner. |

## D36–D50
| ID | Requirement | Status | Implementation files | Test evidence | Remaining work |
|---|---|---|---|---|---|
| D36 | Scan dependencies/changes for vulnerabilities | Not started | none | None | Pick scanner per repo. |
| D37 | Scan for secrets; never commit | Partial | `scripts/adf.py check` (4 markers), `scripts/adf_coord.py` (regex redaction/handover scan) | `test_no_secrets_in_repo`, Log and Handover secret tests | Real secret scanner and pre-commit hook. |
| D38 | Tests for new functionality | Partial | `tests/` | 40 tests (`tests/`) | Coverage not measured. |
| D39 | API compatibility checks; breaking changes need approval | Not started | none | None | Per-repo contract tests. |
| D40 | Review AWS cost estimates | Not started | `agents/specs/adf-devops.json` (role) | None | Cost review checklist. |
| D41 | Update architecture diagrams on boundary change | Not started | none | None | Diagram location and trigger. |
| D42 | Versioned central API contract registry | Not started | none | None | Registry format. |
| D43 | Responsive frontend tests | Not started | none | None | Baselines and tooling not agreed. |
| D44 | Accessibility tests | Not started | none | None | Same. |
| D45 | Performance regression tests | Not started | none | None | Same. |
| D46 | Rollback instructions | Partial | `docs/install-rollback-macos.md`, `scripts/adf.py rollback` | `tests/test_adf.py` Install (rollback, force/backup) | Per-project rollback template. |
| D47 | Release notes from verified changes | Not started | none | None | Generator. |
| D48 | Privacy and tenant-isolation review with negative authorisation tests | Partial | `adf-reviewer`, `adf-qa` role text | None | Review checklist; negative-authorisation tests belong in project repos. |
| D49 | Agents may challenge with evidence; block until resolved | Partial | `adf-reviewer.json`; handover validator rejects `reviewed` without independent evidence | `test_reviewed_needs_independent_evidence` | Findings log format. |
| D50 | Require real test and review evidence; distinguish states | Partial | `scripts/adf_coord.py validate-handover`, `templates/handover.md` | `tests/test_coord.py` Handover | Wire into workflow. No independent review has completed yet. |

## Counts (computed from the tables, 50 rows)
Implemented (unreviewed) 4 (D12, D20, D21, D32). Partial 18 (incl. D11 docs part). Documented 12. Not started 14. Blocked 1 (D1; D11 Trello part also blocked).
Test totals: 40 tests, all pass (`tests/test_adf.py`, `tests/test_coord.py`).
