# Next tasks for automated agent coordination

Approved scope: Phases A, B, C (done or in progress; see handover). Items below are NOT approved and need the owner.

| # | Task | Covers | Needs |
|---|---|---|---|
| 1 | Second separate-session review of the fix commit | D9, D49, D20, D21, D24, D32 | A new reviewer session (not the author) |
| 2 | Lock the installer against concurrent runs; run gitleaks; Windows or documented unsupported | D20, D37 | none |
| 3 | Validate Trello access and capabilities, then define a task-provider interface | D1, D11 | Owner provides access |
| 4 | Worktree helper (`git worktree add` bound to a reservation) | D13, D24 | none |
| 5 | Protected-branch and no-merge guard (git hook) | D6, D8, D16 | none |
| 6 | Project-policy file (PR on/off, environments, limits) read by tools | D7, D15 | Owner |
| 7 | Daily report generator from the activity log | D18, D35 | Schedule and channel from owner |
| 8 | Central, cross-machine reservation and log store | D24, D33 | Owner picks the store |
| 9 | Test `adf-*` specs under kiro-cli on a scratch install | B10, D20 | Owner approves install |
| 10 | Install Codex CLI and test `AGENTS.md` pickup | Codex compat | Owner |

Out of scope: provider auto-switching (D28), Ollama (D29), model routing (D31), deployments, spend.
