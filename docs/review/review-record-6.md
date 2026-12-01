- Reviewer: adf-reviewer
- Session: dashboard_chat-6-1796034638
- Reviewed commit: 1214eb7
- Verdict: PASS WITH CONDITIONS

# Review record 6: focused re-review of the round-5 fixes

## Provenance (recorded by the author session)
- `adf-reviewer` (read-only tools) in dashboard chat `chat-6-1796034638`, 2026-12-01T00:17 UTC, scope M1 to M3 only, package `docs/review/review-package-round5-fix.md`. Reviewed `1214eb7` = implementation `939af8c` + package and handover (docs only).
- Caveat: same dashboard chat as the round-5 review and the original boundary author (after `/agent` switches); the package asked for a new chat. No QA session ran for this round. Same model family. Not human review; independence not authenticated.
- Recorded as PASS WITH CONDITIONS by the owner on 2026-12-01. Text below is the reviewer's reply, paths shortened.

## Reviewer's report (verbatim except paths)

**Re-review of `1214eb7`: M1 resolved, M2 partially resolved, M3 unresolved as prevention**

I read HEAD as `1214eb7` from `.git/refs`. I could not run tests, scripts or `git diff`, so I judged the `939af8c` changes by reading the files at HEAD. No live checks have been run.

| Finding | Status | Control type |
|---|---|---|
| M1 | Resolved | Static validation |
| M2 | Partially resolved | Crew runtime gate, never exercised live |
| M3 | Unresolved as prevention | Detection only |

**M1: Resolved (static).**
- `boundary_errors` in `scripts/adf.py` now compares every `tools`, `allowedTools` and `excludedTools` entry to an exact per-role set.
- That closes the glob, case, padding and sub-agent-name shapes from my first review.
- It also rejects `mcpServers`, `includeMcpJson` set to anything but false, duplicates, unknown role names and `toolsSettings` outside the PM.
- It runs through `check()`, which runs before install and sync.
- I found no bypass. What KAS mounts at run time is still untested (T3).

**M2: Partially resolved (Crew runtime control plus prompt).**
- **I was wrong in round 5.**
  - `subagent_manager/admission/gate.py` calls `_vet_parent_available_agents(policy, execution.template_id, …)` on every `spawn_run`.
  - That value is the effective child template, which covers a no-agent spawn and `crew=`.
  - `spawn_allowlists.py` says it honours `availableAgents` for `spawn_run`.
  - The check runs under `_gate` and does not depend on approval mode. It also fails closed when the parent spec is unreadable.
- **Still open:**
  1. **Offline evidence skips parent resolution.**
     - `docs/pilot/verify_spawn_targets.py` calls the vet function with a hand-built policy.
     - It never tests parent-template resolution or a no-agent spawn.
     - If the PM chat's execution record has no `template_id`, `parent_spawn_policy` returns `("", (), ())` and every target is allowed.
     - Whether `/agent adf-project-manager` sets that id is unproven (T2).
  2. **`backend` and `model` are not gated.**
     - The gate vets only the template name.
     - Claim 2 of `docs/review/review-package-round5-fix.md` says it refuses a `backend` override, and that claim is wrong.
     - The trust model and disposition docs do say this correctly.
     - The only barrier is the PM prompt, plus Crew refusing a backend that isn't installed.
  3. **Global install only.** The gate only holds for a user-level PM spec, so it needs a global install.

**M3: Unresolved as prevention. Resolved as detection.**
- **Detection (resolved):**
  - `preflight` is read-only on the destination and checks permissions, drift, extra files, the manifest and the repo's `git status`.
  - A baseline covers every file in the folder, including `kirocrew*.json`.
  - `scripts/adf_probe.py` creates and removes one new file with `O_EXCL|O_NOFOLLOW`. It never touches an existing file.
- **Prevention (unresolved):**
  - Nothing blocks writes to `~/.kiro/agents`. The disposition doc says `agent.sandbox_readonly_paths` is `[]`. I did not check that setting myself.
  - Both tools run only when a person runs them. The probe is untested (T1).
- **Smaller gaps:**
  - `preflight` compares to repo `HEAD`, not a pinned reviewed commit. A writer role that commits a bad `adf.py` would still pass.
  - A baseline stored in a folder agents can write to can be rewritten.

**Documentation:** The docs label controls correctly. `docs/trust-model.md` and `docs/review/review-record-5-disposition.md` mark the prompt rules as unenforced and list `backend` and `model` as unenforced. Only the review package claim is wrong.

**Before the global install**
- Run T1 and T2 live. T2 must show a refusal with code `agent_not_available` for `kirocrew`, for a spawn with no agent named, and for `kirocrew-research`.
- Owner decides on `agent.sandbox_readonly_paths`.
- Fix claim 2 in the review package.
- Optionally pin the reviewed commit hash in `preflight`.

**Verdict: PASS WITH CONDITIONS** for `1214eb7`. No Critical, High or new Medium findings. M2 and M3 stay Medium until the live checks and the sandbox decision are done.

## Disposition (author)
| Condition | Done |
|---|---|
| Claim 2 wrong (`backend`) | Corrected in `docs/review/review-package-round5-fix.md` |
| Pin preflight to the reviewed commit | Procedure step, no code change: `git diff --quiet 939af8c -- agents/specs scripts tests` must pass before `preflight` (`docs/pilot/round5-runtime-tests.md` P0). The reviewed code stays byte-identical |
| Baseline location | `~/.kiro/adf-baseline/` (0700), added to the same read-only sandbox list as `~/.kiro/agents` in C1, so agent sessions cannot rewrite it once C1 is applied |
| Sandbox decision | Prepared, not applied: `docs/pilot/round5-runtime-tests.md` C1 |
| T1, T2 live | Prepared: pre-install T1 and T3a; post-install T2 and T3b |
