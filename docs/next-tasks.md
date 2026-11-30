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

Out of scope: provider auto-switching (D28), Ollama (D29), model routing (D31), deployments, spend. Windows is unsupported.
