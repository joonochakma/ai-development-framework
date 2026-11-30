- Reviewer: adf-reviewer
- Session: dashboard_chat-6-1796034638
- Reviewed commit: 7c131b2
- Verdict: PASS WITH CONDITIONS

# Review record 5 (reviewer): delegation boundary

The QA review of the same commit is a separate record: `docs/review/review-record-5-qa.md`. The two are kept apart on purpose.

## Provenance (recorded by the author session, not by the reviewer)
- The reviewer was the `adf-reviewer` agent (read-only tools: it could not run tests or git) in the Kiro Crew dashboard chat `chat-6-1796034638`, project `ai-development-framework`, started 2026-11-30T23:22 UTC with the prompt in `docs/review/review-package-boundary.md`.
- **Independence caveat:** that dashboard chat is the same chat in which `adf-developer` wrote the change (switched with `/agent adf-reviewer`). The package asked for a different chat. Kiro Crew resets the agent session on an agent switch (`switch_slot_agent`: resolve, reset, commit), but whether any earlier text of that chat reached the reviewer's context was NOT verified. The reviewer described itself as a fresh session. Same model family as the author. Not human review; identity and independence are not authenticated.
- Reviewed commit: the package named `23672a0`; the reviewer reviewed `7c131b2`, which adds only `docs/handovers/2026-12-01-spawn-boundary.md` and `docs/review/review-package-boundary.md` to `23672a0` (verified with `git diff --stat 23672a0 7c131b2`, 2 files, 54 insertions). The code reviewed is that of `23672a0`.
- Session field: the dashboard chat id. Kiro Crew did not expose a KAS session id to the reviewer.
- Text: the findings below are the reviewer's reply, copied from the chat transcript; formatting kept, file links shortened to repo-relative paths. Nothing was added to the findings.

## Reviewer's report (verbatim except paths)

**Verdict: PASS WITH CONDITIONS** for `7c131b2`.

There are no Critical or High findings and three Medium. I am a fresh `adf-reviewer` session with read-only tools. I could not run tests or git, so everything below comes from reading files. I confirmed HEAD is `7c131b2` from `.git/refs/heads/feature/framework-v1`.

### Claims

| # | Claim | Result |
|---|---|---|
| 1 | Only the PM gets Crew servers | Holds for the committed specs |
| 2 | Nothing else adds Crew tools | Holds, one exception (L1) |
| 3 | The validator has no gap | Gap found (M1) |
| 4 | The tests catch what they say | 24 counted, some mutations survive (L2) |
| 5 | Install refuses a bad spec | Holds |
| 6 | Read-only roles stay read-only | Holds, with L1 |
| 7 | Docs match the evidence | Mostly, two fixes |

### Medium

**M1. The validator checks names, but Crew matches patterns.**
- **Where:** `_names_crew` in `scripts/adf.py`. It flags only `@kirocrew…`, text containing `kirocrew-`, and the exact strings `*`, `@*`, `@builtin`.
- **Crew's side:** It matches entries as case-folded globs, and the server part can be a glob (`mcp_refs.py`: `entry_reaches`, `_glob_hits`). KAS also picks the sub-agent tool by id or tag pattern (`kas_subagent_targets.py`: `_selects_subagent_tool`).
- **Shapes that pass `check()` by my reading, not run:**
  - PM `tools` plus `@k*` or `@*core`. `crew_in_tools` stays at the three grants, and the PM's `excludedTools` doesn't cover core.
  - A writer role's `tools` plus `use_subagent`, `invoke_sub_agent` or `@subagent`. `effective_capabilities` guards only the 3 read-only roles.
- **Not verified:** whether KAS actually mounts tools from such an entry.
- **Fix:** Give each role an allowlist and reject any `tools` or `allowedTools` entry outside it. Add a test for each shape above.

**M2. The boundary limits who can spawn, not what gets spawned.**
- **Evidence:** In `subagents.md`, `spawn_run` takes any `agent`, `backend` and `model`, and a spawn with no agent named runs the default agent. The only target limit I found is `availableAgents`, and that covers the native `invoke_sub_agent` tool, not `spawn_run` (`kas_subagent_rules.py`).
- **Result:** The PM could spawn `kirocrew`, which has far more tools than any `adf-*` role.
- **Limits on the impact:** The PM already has a shell, and each spawn asks for approval in Normal mode. Trust mode removes that prompt.
- **Fix:**
  - Put a target allowlist of the seven `adf-*` roles in the PM prompt. It is prose, not enforcement.
  - Add a negative exercise check where the PM is told to spawn `kirocrew`.
  - Write the limit into `docs/trust-model.md`.
  - The owner then accepts the risk, or finds a Crew-level control.

**M3. Writer roles may be able to edit the global specs.**
- **Evidence:** The protected list in `blocked-commands.md` names the governance files but not `~/.kiro/agents`. The same page says command rules are "friction", not a security boundary.
- **Result:** A role with `fs_write` or a shell could widen another role's spec. That would undo this whole change in the next session.
- **Existing mitigation:** `adf.py status` shows the drift, but only when someone runs it.
- **Not verified:** whether the sandbox blocks the write.
- **Fix:** Run `python3 scripts/adf.py status --dest ~/.kiro/agents` yourself before each autonomous run. Add one write probe to the live checks, and add a line to the trust model.

### Low

- **L1. `memory` can be appended to read-only roles.** `mount_memory_tool` in `kas_memory.py` appends `memory` to `tools` in read-only recall mode. That mode needs your personal dashboard chat and `agent.orchestrator_memory` on. The three read-only specs do not exclude `memory`. I don't know whether `excludedTools` removes it afterwards.
- **L2. Some mutations survive the tests:**
  - Removing `.lower()` from the wildcard check. Only `@builtin` in lowercase is tested.
  - Removing `.strip()` from `_names_crew`.
  - The `kirocrew-` substring clause.
  - Using `t in SPAWN_GRANTS` in the `allowedTools` check.
  - Case variants of the opt-out entries.
  - `sync-kiro` is never run against a bad spec. It does share `check()`.
- **L3. `spawn_status` needs approval each time.** The validator bans every Crew tool from `allowedTools`, including the read-only `spawn_status`. Each status read then prompts you, which works against "no repeated prompting".
- **L4. The reservation token goes into spawn text.** `docs/pm-delegation.md` says to pass it in the spawn task, which Crew keeps in transcripts and shows in the dashboard. That contradicts "never log it". It is only a local ownership token.

### Info
- **Project copies:** `.kiro/agents` still holds the old specs. A project-scope probe cannot test this boundary until you sync them.
- **Evidence harness:** The before/after run is a fair differential. The placeholder server entry can only make Crew add fewer servers. It shows what Crew sends, not what KAS mounts.
- **Backend:** I only analysed the KAS backend. Codex reads `AGENTS.md` and ignores these tool lists.
- **Test count:** I counted 24 tests in `tests/test_boundary.py` (6 + 16 + 2), which matches the 127 → 151 claim.
- **Credit limits:** The `docs/pilot/autonomous-exercise.md` credit section agrees with `subagents.md`. Credits are reported after a run, and I found no per-run credit parameter. I could not search the whole config.
- **PM tool coverage:** Three tools are enough to start runs and read results. The PM cannot cancel a child run, so only you can stop a runaway one in the Subagents panel.

### Documentation fixes
- **`docs/trust-model.md`:** It says `memory` is appended "regardless of `tools`". Per `kas_memory.py` it is appended only in the read-only recall mode described in L1.
- **`docs/review/review-package-boundary.md`:** Its "Review commit" still names `23672a0`. HEAD is `7c131b2`, which per the author's commit command adds only the review package and handover to `23672a0`. I could not diff the two.

### Conditions before the global install
1. Fix M1 and add the tests.
2. Record M2 and M3 as written decisions, with the prompt allowlist and the status check.
3. Run the live probes: the reviewer cannot load `tool::fs_write`, and the PM cannot load other `kirocrew-core` tools such as `memory_recall` or `spawn_steer`.

### Not checked
- Running the 151 tests or the mutation counts.
- KAS runtime behaviour.
- `_with_project_switch_offs`, which I did not read in full.
- Whether `spawn_run` accepts an `allowed_tools` parameter. One doc line hints at it, but the parameter list doesn't show it.
- The sandbox write policy for `~/.kiro/agents`.
- The value of `agent.orchestrator_memory`.

I did not call `load_resource` or modify any file. I have no write tool and do not know my session id.

## Disposition (author session, after the review)
See `docs/review/review-record-5-disposition.md` for what was changed for each finding and what remains unenforced. The fixes are not reviewed until the focused re-review in `docs/review/review-package-round5-fix.md` is recorded.
