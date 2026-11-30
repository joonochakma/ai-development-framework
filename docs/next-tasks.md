# Proposed next tasks: automated agent coordination

These are **proposals**. None is approved. Each needs owner approval before work starts (policy: scope additions need human approval).

| # | Task | Covers | Depends on | Notes |
|---|---|---|---|---|
| 1 | Independent review of current branch and fixes to findings | D49, D50 | A reviewer who is not the author | First. Blocks claims of completion. |
| 2 | Confirm D1–D20 numbering with owner | D1–D20 | Owner | Traceability is incomplete without it. |
| 3 | Installer hardening: `--dry-run`, backup, no silent overwrite, path checks, more tests | D38, D46 | 1 | Findings from review sections 2–3. |
| 4 | Task reservation file and lock, plus worktree helper script | D24, B6 | 3 | Local file first. A central store is a later decision. |
| 5 | Handover lint: required fields, status vocabulary, no secrets | D21, D32, D50 | none | Small, testable. |
| 6 | Activity log schema and writer with redaction | D33, D25 | 5 | Append-only file in repo or a separate repo; owner decides. |
| 7 | Resume checker: verify branch, commit, tree, tests vs handover | D21, D32 | 5 | |
| 8 | Protected-branch and no-merge guard (git hook script) | B3 | none | |
| 9 | Daily report generator from log | D35 | 6 | Schedule and channel pending owner; no cron without approval. |
| 10 | Validate Kiro subagent orchestration with `adf-*` specs on a scratch install | B10 | Owner approves install | Needed before claiming auto-orchestration. |
| 11 | Install Codex CLI and test `AGENTS.md` pickup | Codex compat | Owner | Needed before any Codex-native work. |

Out of scope until approved: provider auto-switching (D28), Ollama (D29), model routing (D31), deployments, AWS spend.
