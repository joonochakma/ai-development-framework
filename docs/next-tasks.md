# Next tasks for automated agent coordination

Approved scope: Phases A, B, C and the round-2 remediation (done in the latest commit; see handover). Items below are NOT approved unless marked.

| # | Task | Covers | Needs |
|---|---|---|---|
| 1 | Backlog code fixes from round 4 (each needs verification by a new session): R4-01 store `mode & 0o777` and add a sticky-bit test; R4-02 raise on SIGTERM/SIGHUP so the undo runs, report orphan `.adf-backup/<stamp>` folders in `status`; R4-03 re-add `pwd`/`auth` with `=`/`:`; R4-04 resolve commits with `git rev-parse --verify` and fail when `--root` is not a git repo; let `validate-handover` accept the READY verdict vocabulary used by round 4 | D20, D33, D9 | none; changes need a new review before being called verified |
| 2 | Run Gitleaks (`python3 scripts/adf.py scan`), add a pre-commit hook and CI step | D36, D37 | Owner installs Gitleaks (ADF never installs it) |
| 3 | Validate Trello access and capabilities, then define a task-provider interface | D1, D11 | Owner provides access |
| 4 | Worktree helper (`git worktree add` bound to a reservation) | D13, D24 | none |
| 5 | Protected-branch and no-merge guard (git hook) | D6, D8, D16 | none |
| 6 | Project-policy file (PR on/off, environments, limits) read by tools | D7, D15 | Owner |
| 7 | Daily report generator from the activity log | D18, D35 | Schedule and channel from owner |
| 8 | Central, authenticated, cross-machine reservation and log store (real multi-user identity) | D24, D33 | Owner picks the store |
| 9 | Test `adf-*` specs under kiro-cli on a scratch install, including `allowedTools` enforcement | B10, D20 | Owner approves install |
| 10 | Install Codex CLI and test `AGENTS.md` pickup | Codex compat | Owner |
| 11 | Owner probe: `adf-reviewer` calls `load_resource` with `tool::fs_write` and `tool::execute_bash`; observe `adf-documentation` and `adf-project-manager` once each (`docs/pilot/live-validation-2026-12-01.md` section 2) | B10, D48 | Owner runs it in the dashboard |
| 12 | Gateway restart validation with `docs/pilot/restart-validation.sh` (pre, restart, post, diff) | D20 | Owner restarts when no chat runs |
| 13 | Global install of the 8 specs per `docs/rollout-runbook.md` section 3, then repeat the live tests | D20, D23 | Owner approves install; needs #15 first (otherwise every role gets spawn tools) |
| 14 | WBM pilot per `docs/wbm-integration-plan.md`, phase by phase | D23, D48 | Owner approves per phase and per repo |
| 15 | DONE 2026-12-01, unreviewed (fresh-session review pending): spawn boundary: `excludedTools` on 7 roles, 3 spawn grants on `adf-project-manager`, `adf.py check` rule and tests (`docs/rollout-runbook.md` section 4); then the exercise `docs/pilot/autonomous-exercise.md` | D2, D22, D23 | Owner approval; spec and tool change; independent review before the global install |
| 16 | Clear the WBM blockers A1 to A6 in `docs/wbm-preintegration-issues.md` | D23, D48 | Owner decisions |

Out of scope: provider auto-switching (D28), Ollama (D29), model routing (D31), deployments, spend. Windows is unsupported.
