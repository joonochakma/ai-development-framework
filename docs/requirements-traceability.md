# Requirements traceability D1–D50

Evidence date: 2026-11-30 (updated 2026-12-01 after the live dashboard validation, `docs/pilot/live-validation-2026-12-01.md`, and the delegation boundary change, `docs/rollout-runbook.md` section 4). Branch: feature/framework-v1. D1–D20 numbering confirmed by the product owner on 2026-11-30.
Status values: **Implemented (unreviewed)** = code and passing tests exist, and a separate-session review has not yet cleared it. **Partial**, **Documented** (policy text only), **Not started**, **Blocked**.
No requirement is Complete: that needs independent review by a separate session, and nothing is merged or deployed.
Test evidence is from `python3 -m unittest discover tests`. Manual: `kirocrew agent validate agents/specs` (0 problems).

## D1–D20
| ID | Requirement | Status | Implementation files | Test evidence | Remaining work |
|---|---|---|---|---|---|
| D1 | Automatically select the next approved Trello task | Blocked (Trello unverified) | `scripts/adf_coord.py` reservations carry a free-text `source` so any task provider can plug in | None for selection | Validate Trello access and capabilities. Define provider interface. No Trello code by owner decision. |
| D2 | Continue without repeated prompting | Documented | `AGENTS.md`, `workflows/development.md` | None | No automation loop exists. Delegation design: `docs/pm-delegation.md` (not built). |
| D3 | Independently fix minor bugs | Documented | `policies/development-policy-v2.md` | None | Definition of 'minor' as a checklist. |
| D4 | Minor enhancements within defined limits | Documented | same | None | Limits as a checklist. |
| D5 | Automatically commit changes | Documented | `AGENTS.md`, workflow | None | No commit tooling. Agents commit by hand today. |
| D6 | Push feature branches | Documented | workflow | None | Guard against protected-branch pushes. |
| D7 | Create PRs only when project policy permits (default off) | Documented | policy v2; owner decision 2026-11-30: off by default, off for this project | None | No PR code exists by design. Add a project-policy flag if enabled later. |
| D8 | Never automatically merge PRs | Documented | `AGENTS.md` | None | Guard hook. Nothing merges today. |
| D9 | Require independent code review | Partial | `adf-reviewer.json`; `validate-handover` accepts reviewed/merged/deployed only with `reviewer=<id> session=<id> record=docs/review/review-record*.md` where the record has no symlinks, carries Reviewer, Session, Reviewed commit and Verdict, matches the evidence and handover commit, is not FAIL, and names a commit that exists (existence only: not checked that it is on this branch or that the record is committed) | `tests/test_coord.py` Handover, ReviewIntegrity; `tests/test_round3.py` ReviewCommit | Format and consistency are checked. Reviewer independence is NOT proven by any check (`docs/trust-model.md`): a human must confirm a separate session. Round 4 (READY WITH CONDITIONS, `docs/review/review-record-4.md`) reviewed these claims at b38f7e4 (same-model-family agent session, not human review). Commit check is existence-only and weaker than it reads (R4-04). |
| D10 | Run tests and fix failures | Partial | workflow; `resume-check --run` | `tests/test_coord.py` Resume (`--run` pass/fail) | No repair loop. |
| D11 | Update Trello and documentation | Partial (docs); Blocked (Trello) | `docs/`, handovers | handover validator tests | Trello unverified. Doc-staleness check (D27). |
| D12 | Generate persistent handovers | Implemented (unreviewed) | `templates/handover.md`, `docs/handovers/`, `validate-handover` | `tests/test_coord.py` Handover | No generator; agents fill by hand. Demo handover written and validated in the project runtime pilot (`docs/pilot/project-runtime-pilot.md`). |
| D13 | Simultaneous agents with isolated worktrees | Partial | `reserve --worktree --branch --paths` | `tests/test_coord.py` Reservations | Worktree creation helper. Cross-machine store. Pilot: reservations with branch and paths refused a duplicate and an overlapping claim; worktrees not exercised. |
| D14 | Skip blocked tasks and document blockers | Partial | activity log `note`; reservation release | None specific | Blocked-task state and skip logic. |
| D15 | Deploy to approved dev environments within limits | Documented | policy v2, `adf-devops.json` | None | Environment allowlist. No deployment done. |
| D16 | Never autonomously deploy to production | Documented | `AGENTS.md` | None | Guard. No deploy tooling exists. |
| D17 | Identify technical debt and security issues | Not started | none | None | Debt register and scan tooling. |
| D18 | Generate stand-up reports | Partial | `templates/standup.md` | None | Generator from activity log. |
| D19 | Propose agent instruction improvements for human approval | Documented | policy v2; specs in git | None | Approval gate (e.g. CODEOWNERS on `agents/`). |
| D20 | Share version-controlled agent configurations | Partial | `agents/specs/`, `scripts/adf.py` install/sync/rollback (dir-fd `O_NOFOLLOW` I/O, per-destination lock, hashed backups, edit-safe rollback) | `tests/test_adf.py` Install, Hardening; `tests/test_adf_round2.py` Concurrency, Adversarial | Round 1 (ed12b06) and round 2 (b2f979c) found issues, remediated in the commit after b2f979c; reviewed by a same-family agent session in rounds 1-4 (not human review); sticky-bit manifest lock-out (R4-01) and signal handling (R4-02) are open Lows in the backlog. Not installed anywhere by owner decision. kiro-cli runtime loading untested. Project-scoped install done 2026-11-30 into `.kiro/agents` (8 specs, validate 0 problems); Kiro Crew's roster finds them only with this repo as project; live dashboard sessions 2026-11-30: 6 of 8 agents seen in a transcript, 2 owner-reported (`docs/pilot/live-validation-2026-12-01.md`). Global install planned (`docs/rollout-runbook.md` section 3), not done, and held back until the spawn boundary is reviewed. |

## D21–D35
| ID | Requirement | Status | Implementation files | Test evidence | Remaining work |
|---|---|---|---|---|---|
| D21 | Resume unfinished work from durable handovers | Partial | `scripts/adf_coord.py` (`validate-handover`, `resume-check`), `templates/handover.md` | `tests/test_coord.py` Handover, ReviewIntegrity, Resume | Remediated after rounds 1-2; reviewed in round 4 at b38f7e4 (not human review); real-session recovery drill still open. Real-session recovery drill. Pilot: a separate session resumed DEMO-1 from its handover alone (`resume-check` ok). |
| D22 | Prioritise by dependencies and value | Documented | `agents/specs/adf-project-manager.json` | T2 (spec exists) | Ranking rule not implemented; task selection needs a provider (D1). |
| D23 | Assign by specialisation | Partial | `agents/roles.md`, `agents/specs/` | `tests/test_adf.py` Specs | Role-to-task routing table. Live `/agent adf-<role>` invocation observed for 6 of 8 roles (2026-11-30). Spawning project agents from an agent session is unsupported in Kiro Crew 0.13.1 (user-level only); delegation boundary implemented 2026-12-01 (`agents/specs/*.json` `excludedTools`, PM three spawn grants, `adf.py boundary_errors`, `tests/test_boundary.py`): unreviewed, not live-tested; delegation itself (PM spawning roles) not built or run (`docs/pm-delegation.md`, `docs/pilot/autonomous-exercise.md`). |
| D24 | Central task reservation; isolated worktrees | Partial | `scripts/adf_coord.py` reservations: store lock, schema validation, normalised paths, owner token (hash stored), private 0700 state dir, case-insensitive id collision check and create-only writes, same conflict check for reserve and recover | `tests/test_coord.py` Reservations, ReservationHardening, OwnershipAndSchema; `tests/test_round3.py` Reservations | Local machine, single OS user only. Token check is local ownership verification, NOT authenticated multi-user identity (`docs/trust-model.md`). Worktree helper. Reviewed in round 4 at b38f7e4. Pilot: token-less release refused, release with token ok. |
| D25 | Versioned development memory in GitHub; no credentials | Partial | `docs/handovers/`, `scripts/adf_coord.py` redaction | `tests/test_coord.py` Log; `test_no_secrets_in_repo` | Memory layout; central GitHub store. |
| D26 | Reusable validated solutions in GitHub | Not started | none | None | `solutions/` format and validation. |
| D27 | Auto-update stale docs; approval for big deletions | Not started | none | None | Staleness check. Deletion-size guard. |
| D28 | Provider switch on usage limit only if supported and authorised | Documented | `adapters/README.md` | None | Not implemented. Needs validated adapters and owner authorisation. |
| D29 | Optional JC Lab Ollama adapter | Not started | `adapters/README.md` (note) | None | Connectivity, data handling, quality validation. |
| D30 | Track token/cost metrics; unknown if unavailable | Partial | `templates/handover.md`, `templates/standup.md` (fields) | None | Metric source not verified. |
| D31 | Route simple tasks to cheaper models within budget | Not started | none | None | Model routing rule. Kiro spec `model` field exists; routing unverified. |
| D32 | Recover interrupted sessions; verify state first | Partial | same as D21 | same as D21 | Same as D21. |
| D33 | Central activity log with evidence; redact secrets | Partial | `scripts/adf_coord.py` (`log`, JSONL, 0600, `O_NOFOLLOW`), `scripts/adf_secrets.py` redaction | `tests/test_coord.py` Log, Redaction (17 synthetic credential formats); `tests/test_round3.py` Secrets (prose kept, round-3 formats, no ReDoS) | Redaction is best effort, still misses bare high-entropy strings and some structured forms (listed in `docs/trust-model.md`), and is not a scanner. Central (cross-machine) log; wire agents to call it; commit/test fields are caller-supplied, not verified. Pilot activity log: 6 events, token absent. |
| D34 | Escalate only when needed; continue unrelated work | Partial | `scripts/adf_coord.py` activity log (blocker notes) | None specific | Blocker register format. |
| D35 | Daily progress report | Partial | `templates/standup.md` | None | Generator. Schedule and channel pending owner. |

## D36–D50
| ID | Requirement | Status | Implementation files | Test evidence | Remaining work |
|---|---|---|---|---|---|
| D36 | Scan dependencies/changes for vulnerabilities | Not started | none | None | Pick scanner per repo. |
| D37 | Scan for secrets; never commit | Partial | `scripts/adf.py scan` (runs Gitleaks only if already installed; `.gitleaks.toml`), `scripts/adf.py check` and `adf_secrets.py` patterns | `tests/test_adf_round2.py` and `tests/test_round3.py` Scan (wrapper, history plus working-tree passes, with fake executables), `test_no_secrets_in_repo`, Redaction | Gitleaks 8.30.1 was run once on 2026-11-30 (`docs/pilot/scratch-pilot-2026-11-30.md`): 0 findings in history and, after deleting generated `__pycache__` folders, 0 in working-tree files. That is one run with default rules, not coverage proof. Pre-commit hook and CI step not built. |
| D38 | Tests for new functionality | Partial | `tests/` | 151 tests (`tests/`) | Coverage not measured. |
| D39 | API compatibility checks; breaking changes need approval | Not started | none | None | Per-repo contract tests. |
| D40 | Review AWS cost estimates | Not started | `agents/specs/adf-devops.json` (role) | None | Cost review checklist. |
| D41 | Update architecture diagrams on boundary change | Not started | none | None | Diagram location and trigger. |
| D42 | Versioned central API contract registry | Not started | none | None | Registry format. |
| D43 | Responsive frontend tests | Not started | none | None | Baselines and tooling not agreed. |
| D44 | Accessibility tests | Not started | none | None | Same. |
| D45 | Performance regression tests | Not started | none | None | Same. |
| D46 | Rollback instructions | Partial | `docs/install-rollback-macos.md`, `scripts/adf.py rollback` (hash-verified backups, refuses over later edits, saves edits under `--force`, symlink-safe, undoes itself on failure) | `tests/test_adf.py` Hardening; `tests/test_adf_round2.py` Adversarial | Per-project rollback template. Guide describes macOS behaviour tested only in temp directories. Guide corrected after round 4 (mandatory backup, signal limits); SIGTERM/SIGHUP/SIGKILL during a forced install are not undone (R4-02, backlog). |
| D47 | Release notes from verified changes | Not started | none | None | Generator. |
| D48 | Privacy and tenant-isolation review with negative authorisation tests | Partial | `adf-reviewer`, `adf-qa` role text | Live: a rejected `adf-qa` write left no file (`docs/pilot/live-validation-2026-12-01.md`); this is a tool-approval test, not a tenant-isolation test | Review checklist; negative-authorisation tests belong in project repos. Role boundary now also enforced by `adf.py check`: wildcard grants, hand-declared kirocrew servers and crew tools outside the PM are rejected (unreviewed). |
| D49 | Agents may challenge with evidence; block until resolved | Partial | `adf-reviewer.json`; `validate-handover` rejects a FAIL verdict (see D9); `docs/review/review-record*.md` hold findings | `tests/test_coord.py` ReviewIntegrity | Findings log format; no mechanism blocks completion beyond the handover check. |
| D50 | Require real test and review evidence; distinguish states | Partial | `validate-handover`: structured review evidence tied to a record, commit and verdict; real command results for `implemented`; duplicate fields rejected | `tests/test_coord.py` Handover, ReviewIntegrity | Wire into workflow. Independence is not provable by the check. No independent review of the remediation yet, so nothing here is independently verified. |

## Counts (computed from the tables, 50 rows)
Blocked (Trello unverified): 1; Documented: 12; Implemented (unreviewed): 1; Not started: 14; Partial: 21; Partial (docs); Blocked (Trello): 1
Test total: 151 tests, all pass (`tests/test_adf.py`, `tests/test_adf_round2.py`, `tests/test_round3.py`, `tests/test_coord.py`, `tests/test_boundary.py` (24, added 2026-12-01 for the delegation boundary)). Round 3 (PASS WITH CONDITIONS, commit 475c54a) found 2 Medium and 10 Low issues; they are fixed in the later commit, which no independent session has reviewed (round 4 done: READY WITH CONDITIONS).
