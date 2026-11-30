# Next tasks for automated agent coordination

Approved scope: Phases A, B, C and the round-2 remediation (done in the latest commit; see handover). Items below are NOT approved unless marked.

| # | Task | Covers | Needs |
|---|---|---|---|
| 1 | Round 4 review of the round-3 remediation by a fresh separate session, recorded in `docs/review/review-record-4.md` | D9, D20, D21, D24, D37, D46, D49, D50 | A new reviewer session (not the author, not the round-2 chat, ideally not the round-3 subagent). Needs the owner's go-ahead (round 3 was the approved one) |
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
