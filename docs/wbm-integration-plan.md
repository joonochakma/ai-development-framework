# Plan: using the ADF agents on the WBM repositories

Updated 2026-12-01: read `docs/wbm-preintegration-issues.md` (blocking issues A1 to A6) and `docs/rollout-runbook.md` first. Global install must wait for the spawn boundary (runbook section 4).

Status: PLAN ONLY. No WBM repository was modified for this plan. WBM files were read-only (`git status`, `git log`, `AGENTS.md`, directory listings) on 2026-12-01. Each step that changes a WBM repo needs your written approval, per repo.

## Gate: do not start until
1. The live checks in `docs/pilot/live-validation-2026-12-01.md` pass, including the `load_resource` probe (section 2) and the two agents not yet observed.
2. You choose the visibility option below.
3. You decide that WBM may use the ADF roles at all. The WBM calendar work in flight (infra PR #62 and draft PR #63, calendar source registration) is not blocked by ADF and should not wait for it.

## Facts read from the four repositories (2026-12-01)
Location: `/Users/joonopohrchakma/Documents/ChatGPT/WBM 2/` (a `planning` folder sits beside the four repos).

| Repo | Branch (upstream) | Own rules | CI workflows | Notes |
|---|---|---|---|---|
| `wbm-frontend` | `docs/alpha-calendar-status` (upstream gone) | `AGENTS.md` 64 lines: work only in this repo; Next.js App Router, strict TypeScript, Tailwind; no deploy; tenant isolation | `ci`, `release`, `security` | no `.kiro` folder |
| `wbm-backend` | `test/calendar-operator-sdk-qualification` (upstream gone) | `AGENTS.md` 109 lines: work only in this repo; Spec Kit layout; Cognito token checks; deny by default; CDK belongs in infra | `ci`, `release`, `security` | no `.kiro` folder |
| `wbm-infrastructure` | `feat/cognito-wbm-branding` (upstream gone), **5 uncommitted modified files** (IAM trust and local-operator changes; corrected 2026-12-01, see `docs/wbm-preintegration-issues.md`) | `AGENTS.md` 102 lines: synth-only unless authorised; AWS operations, IAM, bootstrap, deploy need explicit authorisation | `ci`, `deploy-dev`, `deploy-prod`, `qualify-cosign-source`, `release`, `security` | no `.kiro` folder; do not touch the uncommitted files (backup patch kept outside the repo) |
| `wbm-docs` | `docs/calendar-setup-ready-checkpoint` | `AGENTS.md` 7 lines: shared instructions; do not merge, deploy, resume Actions, change live AWS or add paid services; "Do not assume tool-native agent configuration" | none | no `.kiro` folder |

Every repo already has an `AGENTS.md`. ADF's rule is that project restrictions win. So ADF must add to them, never replace them. None of the 4 branches is a clean base for new work: three have a gone upstream and one has uncommitted edits. Blocking issues, evidence and decisions: `docs/wbm-preintegration-issues.md`.

## Rules the plan keeps
- Each repo's own `AGENTS.md` and specs take precedence over `AGENTS.md` of ADF.
- One repo per task; other repos are read-only references (the repos say so themselves).
- No PRs unless the repo's policy allows (D7). No merge, no deploy, no AWS operation, no spend by any agent. Production deploy workflows are never run by an agent.
- Secrets stay out of prompts, logs, commits and Trello (`wbm-docs` rule). The private operator config lives outside the repos and stays there. Agents are not given its path.
- Trello is not used (D1 unverified).
- Member data and tenant data stay out of prompts. Negative authorisation tests are required for auth work (D48).

## How the WBM sessions see the agents: pick one
| Option | What changes | Pros | Cons |
|---|---|---|---|
| **A. Global install** | Install into `~/.kiro/agents` (`docs/global-install-plan.md`). No WBM file changes. | No WBM repo touched. Works for all four, and for `spawn_run`. | Changes behaviour for every chat (see that plan). |
| **B. Project install per repo** | `adf.py install-kiro --dest <repo>/.kiro/agents` in each repo. | Smallest blast radius per repo. | Needs a `.gitignore` line in each repo (a WBM change). No `spawn_run`. Four copies to sync. |
| **C. Open the ADF repo as the project, point agents at a WBM path** | None | Nothing installed. | An agent whose project is ADF may not be allowed to write to the WBM repo (sandbox and `cwd` rules). Untested. |

Recommended: **A** after the gate, because delegation (`docs/pm-delegation.md`) needs it and it changes no WBM file. Option B needs a per-repo approval of the `.gitignore` edit.

## Phases
| Phase | Scope | Writes to a WBM repo? | Exit evidence |
|---|---|---|---|
| 0 | Gate above; choose option; decide on the dirty `wbm-infrastructure` tree (you commit, stash or leave it; the agents do not) | No | Your decisions, recorded in a handover |
| 1 | **Read-only role pilot** on `wbm-docs` and `wbm-backend`: `adf-architect` reviews the repo map against `architecture/system.md`; `adf-reviewer` reviews one merged change; `adf-product-analyst` lists open scope questions. Findings in the reply or in `docs/review/` of the ADF repo | No | Review records in the ADF repo; each states commit and repo |
| 2 | **Docs-only change**: `adf-documentation` proposes a handover or checkpoint update for `wbm-docs`, on a new branch from a clean base you name, pushed to a feature branch. No PR | Yes (docs only, approved) | Commit hash, `git diff --stat`, handover validated with `validate-handover` |
| 3 | **One small backend or frontend task** with the full loop: PM reserves, developer implements on a feature branch, QA runs tests (including a negative authorisation test), reviewer reviews in a fresh session, documentation updates the handover | Yes, one repo, approved task ID | Tests and CI output, review record, handover |
| 4 | Infrastructure tasks: **synth-only**. DevOps reviews cost, rollback and IAM in the CDK diff. No `cdk deploy`, no AWS CLI, no bootstrap | Only after separate approval | Synth output, cost note, review record |
| 5 | Delegation by the PM across repos (`docs/pm-delegation.md`), one repo at a time | Per task | Same as phase 3 |

Stop between phases for your approval.

## Role assignments
| Repo | Main roles | Always blocked |
|---|---|---|
| `wbm-frontend` | developer, qa (responsive, accessibility, tenant checks: D43, D44), reviewer, documentation | deploy, publishing assets |
| `wbm-backend` | developer, qa (negative authorisation), architect (contracts, D39, D42), reviewer | AWS provisioning (belongs to infra), real tenant data |
| `wbm-infrastructure` | devops (cost D40, rollback D46), architect, reviewer, developer for synth-only CDK | deploy, IAM change, bootstrap, DNS, live resources |
| `wbm-docs` | documentation, product-analyst, project-manager | changing decisions without owner approval |

## Risks and open questions
1. The three repos with a gone upstream and the dirty infra tree: which branch is the base for each pilot task? Needs your answer, not a guess.
2. A global user-level `adf-*` spec changes tool and approval behaviour compared with the project copies (see the global plan). Re-test after install.
3. Sandbox: a session on one repo may not write to a sibling folder (`wbm-docs` says to check workspace access). Each task must open its repo as the project.
4. Credits: each spawned run costs credits; set a cap per task, and stop at it.
5. All reviewers are the same model family; a human must confirm independence before WBM changes are called reviewed.
6. Spec Kit repos (`specs/NNN`) keep their own approval records; ADF handovers do not replace them. Link both.

## Not done and not approved
No install, no branch, no commit, no PR in any WBM repo; no change to `AGENTS.md` of any WBM repo; no AWS command; no secret read.
