# WBM issues to resolve before ADF integration

Read on 2026-12-01 from `/Users/joonopohrchakma/Documents/ChatGPT/WBM 2/` with read-only git commands (`status`, `branch -vv`, `worktree list`, `log`, `diff`, `fetch`) and read-only `gh pr list` / `gh pr view`. `git fetch` updates remote-tracking refs only. Nothing in any WBM repository was edited, committed, reset, stashed or deleted. No WBM `AGENTS.md` was touched or will be: ADF adds nothing to a WBM repo until you approve a phase in `docs/wbm-integration-plan.md`.

Two backups were written **outside** the repositories, mode 700, so that nothing is lost if work is cleaned up later:
| File | Holds |
|---|---|
| `/Users/joonopohrchakma/wbm-backups/wbm-infrastructure-uncommitted-20261201.patch` (187 lines, SHA-256 `31a6d75d...fc12`) | `git diff` of the 5 uncommitted files in `wbm-infrastructure` |
| `/Users/joonopohrchakma/wbm-backups/calendar-worker-20261201/` | 2 `format-patch` files for the unpushed commits plus `uncommitted.patch` of the calendar-worker worktree |

The patches contain an AWS account ID and an IAM user ARN. Keep them private; do not paste them into chats.

Correction: `docs/wbm-integration-plan.md` said `wbm-infrastructure` had 2 uncommitted files. That came from a truncated `git status` (`head -3`). It has **5**.

## A. Must be decided or resolved before any ADF agent works in WBM (blocking)
| # | Issue | Evidence | Why it blocks | Decision or action (owner) |
|---|---|---|---|---|
| A1 | `wbm-infrastructure` main checkout has 5 uncommitted changes that touch IAM trust: `lib/modules/publication.ts` (`oidcTrust` replaced by `publisherTrust(application, c.localDevelopment)`), `lib/publication/config.ts` (`localOperatorArn`, `LocalDevelopmentAccess`, `localDevelopment` field), `lib/publication/policies.ts`, `lib/qualification/publication-controls.ts`, `specs/025-local-development-delivery/plan.md` | `git status --short` and `git diff --stat`: 5 files, +69 -5. Branch `feat/cognito-wbm-branding` has 0 commits ahead of `origin/main`, 42 behind, upstream gone | These edits are the only copy. An agent doing `checkout`, `pull` or `clean` here could lose them. They are security-sensitive (a local operator can assume the publisher role) | You decide: commit them to a new branch from current `origin/main` with a review, keep them uncommitted and mark the repo "no agent work", or drop them. Agents will not choose. Until decided: no agent works in this checkout |
| A2 | `wbm-infrastructure-calendar-worker` worktree holds 2 commits on no remote (`fa9bef7` permit the bound rule on numbered worker versions, `33b9b9d` preserve AWS service dispatch through invoke denies) plus an uncommitted change to `specs/032-controlled-calendar-run/plan.md` (+6) | `git log origin/main..HEAD`: 2 commits; `git branch -r --contains HEAD`: none | Unpushed work on the calendar path. Deleting the worktree or the local branch would lose it | Push to a branch of yours when you choose, or confirm it is abandoned. Agents will not touch `.worktrees/` |
| A3 | PR #63 (`feat/calendar-storage-operator-reader`, draft) is `CONFLICTING` and has no status checks. Its sibling PR #62 merged 2026-11-30T10:17:09Z | `gh pr view 63`: `isDraft true`, `mergeable CONFLICTING`, `statusCheckRollup []`; `gh pr view 62`: `MERGED` | Per your earlier session notes, the operator-reader code was applied to AWS by change set from that branch (`943e5de`). If so, deployed state is ahead of `main`. Needs a rebase on `main`, checks, and review before it can be trusted as the source of truth | Owner approves a rebase and a CI run. Not an ADF task; do it first, with the current tooling |
| A4 | ADF prompts say "Follow AGENTS.md and policies/ in the AI Development Framework" and "templates/handover.md". In a WBM repo these relative paths resolve to the WBM repo, where `policies/` and `templates/` do not exist | `ls` of the 4 repos: no `policies/` or `templates/` (WBM has its own `AGENTS.md`, `docs/`, `specs/`) | Agents would follow only the WBM `AGENTS.md`, and the handover template and review policy would be missing or guessed | Pick: (1) absolute paths to the ADF repo in the prompts, with a read-only grant to that folder (sandbox reach is untested); (2) copy `templates/handover.md` into a WBM repo (a WBM change, needs approval). Test with one read-only task first |
| A5 | WBM `AGENTS.md` files have precedence and differ in strictness. `wbm-docs/AGENTS.md`: "Do not assume tool-native agent configuration"; "Do not merge, deploy, resume Actions, change live AWS resources, or add paid services". `wbm-infrastructure/AGENTS.md`: AWS operations, IAM, bootstrap and deploy need explicit authorisation | `AGENTS.md` of each repo | ADF may not install agent files into a WBM repo or edit these files. A `.kiro/agents` folder inside a repo counts as tool-native configuration | Keep to the **global** install option (A in the integration plan). `adf.py install-codex` would refuse over an existing `AGENTS.md` (exit 2); do not use `--force` |
| A6 | Open release PRs: `wbm-infrastructure` #13, `wbm-backend` #6, `wbm-frontend` #14, each "chore(main): release 0.2.0" (release-please) | `gh pr list` | Merging publishes a release. An agent must never merge them | You merge or leave them. Agents get a standing rule: no merge |

## B. Should be tidied, not blocking if the agents are fenced (needs your approval to act)
| # | Issue | Evidence |
|---|---|---|
| B1 | Stale local branches whose remote is gone: frontend 23 of 25, backend 44 of 46, infrastructure 49 of 57, docs 2 of 4 | `git branch -vv` shows `: gone]` |
| B2 | Checked-out branches are behind `main` with 0 unique commits (`wbm-frontend` and `wbm-backend` and `wbm-docs` 1 behind; infrastructure 42 behind). New work needs a clean base: `origin/main` in a new worktree or branch | `git rev-list --count HEAD..origin/main`; `origin/main..HEAD` is 0 for all four |
| B3 | `wbm-infrastructure` worktrees: `/private/tmp/wbm-release-format-20261117` is `prunable` (directory gone); `.worktrees/wbm-infrastructure-approval-service` is clean on a gone branch | `git worktree list` |
| B4 | Dependabot PRs: infrastructure 7, backend 6, frontend 6 (docs 0). Noise in review queues. Dependency bumps in AWS SDK, TypeScript 7 and Next are not trivial | `gh pr list` |
| B5 | Trello is unverified, so D1 and D11 stay blocked. `wbm-docs` rules say Trello must not hold secrets or member data | ADF `docs/requirements-traceability.md` D1 |
| B6 | Calendar work in flight must not be disturbed: the dedicated calendar feed and secret, the private operator config outside the repos, the pending registration of the calendar source (disabled), and 4 open raw security findings from your earlier sessions | Session notes; not re-read live here |

## C. Fences ADF must keep while A and B are open
1. No ADF agent runs in `wbm-infrastructure` until A1 is decided. First WBM tasks are read-only reviews in `wbm-docs` and `wbm-backend`.
2. Every WBM task starts from a **new** worktree on `origin/main` that you name. Never in the existing checkouts, never in `.worktrees/`.
3. No `git checkout`, `reset`, `clean`, `stash drop`, `branch -D` or `worktree remove` by an agent on any WBM path.
4. No AWS command, no `cdk deploy`, no secret read, no read of the operator config. Agents are not told its path.
5. No PRs and no merges by agents (D7 off; release PRs are yours).
6. A change to a WBM repo needs a written approval naming the repo, the base commit and the task.

## D. Order to clear the blockers
1. A1, A2: decide (commit elsewhere, push, or leave and fence). Takes your decision, not an agent's.
2. A3: rebase and check PR #63.
3. A4: choose the path option and test it with a read-only task.
4. A5, A6: no action; they are standing rules.
5. Then WBM phase 0 and 1 in `docs/wbm-integration-plan.md`.
