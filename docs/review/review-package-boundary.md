# Independent review package: delegation boundary (round 5)

Status: REVIEWED in round 5 (`docs/review/review-record-5.md` reviewer, `docs/review/review-record-5-qa.md` QA), both PASS WITH CONDITIONS; fixes in the next commits, focused re-review package `docs/review/review-package-round5-fix.md`. Correction: the commit actually reviewed was `7c131b2` (`7c131b2d2d363df75439946c772d8d35f0bf6472`), which is the implementation commit `23672a0` plus this package and `docs/handovers/2026-12-01-spawn-boundary.md` only (`git diff --stat 23672a0 7c131b2`: 2 files, 54 insertions). Original text follows. Review commit: `23672a0` on `feature/framework-v1` (base `cfab6fa`). Author session: `adf-developer` in the dashboard chat that wrote it. The review must come from a different, fresh session. All sessions share one model family, so independence is not authenticated and this is not human review.

## What changed (and nothing else)
| File | Change |
|---|---|
| `agents/specs/adf-*.json` (8) | 7 non-PM roles: `excludedTools: ["@kirocrew-core","@kirocrew-cron"]`. `adf-project-manager`: three added `tools` grants `@kirocrew-core/spawn_run`, `spawn_sub_agents`, `spawn_status`, and `excludedTools: ["@kirocrew-cron"]`. `allowedTools` unchanged everywhere |
| `scripts/adf.py` | `excludedTools` added to `ALLOWED`; new constants and `boundary_errors(spec)`; `check()` calls it and also type-checks `excludedTools` |
| `tests/test_boundary.py` | 24 new tests (151 in total) |
| `docs/pilot/verify_default_servers.py`, `project_wire.py`, `verify_default_servers.before.txt`, `.after.txt` | Offline evidence scripts and outputs |
| docs | runbook section 4, trust model, traceability (D20, D23, D38, D48), next-tasks, exercise (credit limits), handover |

Why: Kiro Crew 0.13.1 adds `kirocrew-core` (spawn tools, memory) and `kirocrew-cron` to a user-level custom spec with a non-empty `tools` list unless `excludedTools` names `@<server>` or `@<server>/*` (`acp/default_crew_servers.py`, in `/Applications/KiroCrew.app/Contents/Resources/backend-dist/kirocrew-backend-arm64/lib/python3.12/site-packages/kiro_crew/`). A global install would give every role spawn tools. Not installed globally; the project copies in `.kiro/agents` were NOT synced.

## Claims to challenge
1. After a global install, only `adf-project-manager` gets any Crew server, and only `kirocrew-core` with three tool grants. Evidence offered: `docs/pilot/verify_default_servers.after.txt`. Try to find a spec shape, spelling or case that gets a server or a spawn tool past `boundary_errors` yet still gets mounted by Crew (read `with_default_crew_servers`, `opted_out`, `_references`, `is_custom_agent`).
2. A per-tool grant stops Crew from adding the whole-server grant. Is anything else in Crew (memory tool, `managedToolPolicy`, `template_mcp_additions.merge_at_spawn`, project switch-offs) able to add crew tools regardless?
3. `boundary_errors` rejects: wildcards, hand-declared kirocrew servers, crew tools outside the PM, any crew tool beyond the exact three for the PM, missing opt-outs, an opt-out spelled per tool, spawn tools in `allowedTools`. Find a gap, or a rule that rejects a legitimate spec.
4. The 24 tests catch what they say. A mutation run on 2026-12-01 (validator no-op: 15 of 24 tests fail; PM exact-set rule removed: 3; opt-out rule removed: 4; wildcard rule removed: 1). Find a mutation no test catches.
5. `install-kiro` and `sync-kiro` refuse a boundary-breaking spec (tested by `InstallGate`) and keep the bytes.
6. Read-only roles stay read-only (`effective_capabilities` unchanged).
7. Docs make no claim the evidence does not support. Offline projection shows what Crew sends, not what KAS enforces; live enforcement is untested. Check the credit-limit section of `docs/pilot/autonomous-exercise.md` against the Kiro Crew docs (`subagents.md`): per-run and total limits cannot be hard caps.

Known gaps declared by the author: the PM keeps `execute_bash`; a session granted orchestrator memory gets Crew's `memory` tool appended regardless of `tools`; no live run of any of this; `spawn` approvals per call depend on session mode.

## Rules for the reviewer
Do not edit the repository. Rerun everything yourself. Run experiments only on copies outside the repo (for example `/tmp/adf-r5`), with `PYTHONDONTWRITEBYTECODE=1`. Do not install anything globally, restart the gateway, touch a WBM repository, push, open a PR or merge. Report: every finding with severity (Critical, High, Medium, Low, Info), the evidence, and what you could not check. End with a verdict line: `Verdict: PASS`, `PASS WITH CONDITIONS` or `FAIL` for commit `23672a0`.

## Two fresh sessions (the reviewer has no shell, so QA runs the commands)
Open a new dashboard tab with the project set to `ai-development-framework`, Normal approval mode, for each.

Session A: `/agent adf-reviewer`, then send:
```
Independent review, round 5, of commit 23672a0 on feature/framework-v1. Read docs/review/review-package-boundary.md first and follow its rules. You are read-only: use read_file, grep_search, file_search and list_directory. Review scripts/adf.py (boundary_errors, check), agents/specs/*.json and tests/test_boundary.py against claims 1 to 7. Read Kiro Crew's acp/default_crew_servers.py under /Applications/KiroCrew.app/Contents/Resources/backend-dist/kirocrew-backend-arm64/lib/python3.12/site-packages/kiro_crew/ to check claims 1 and 2. List findings with severity and evidence, what you could not verify, and end with a Verdict line for 23672a0. Do not call any other tool and do not create files.
```
Session B: `/agent adf-qa`, then send:
```
Independent QA, round 5, of commit 23672a0 on feature/framework-v1. Read docs/review/review-package-boundary.md. Do not modify the repository. Run with PYTHONDONTWRITEBYTECODE=1: python3 -m unittest discover -s tests (expect 151 OK), python3 scripts/adf.py check, python3 scripts/adf.py scan. Copy the repo to /tmp/adf-r5 and, only in the copy, try to defeat boundary_errors: mutate specs (case changes, whitespace, duplicate entries, spawn tools in other roles, per-tool exclusions, wildcard spellings, hand-declared mcpServers, non-list fields, a role renamed to adf-project-manager) and report which mutation passes check() when it should fail, and which tests fail with the validator disabled. Also run the bundled-Python scripts docs/pilot/verify_default_servers.py and project_wire.py and compare with the committed outputs. Report results with exact command output and end with a Verdict line.
```
Alternative used in rounds 1 to 4: in a chat with the default `kirocrew` agent, ask it to spawn a `kirocrew-research` subagent with the package and the Session A prompt (it can write its own record). Either way the session must be fresh and must not be this author's chat.

Then paste both replies to the author session. The author records them in `docs/review/review-record-5.md` (Reviewer, Session, Reviewed commit, Verdict header), fixes every Critical, High and Medium finding in new commits, and asks for a re-review of the fix commit by a fresh session.
