# How `adf-project-manager` can delegate to the other seven agents

Status: DESIGN. The spawn boundary (spec grants, validator, tests) was implemented 2026-12-01 and reviewed in round 5 (`docs/review/review-record-5.md`); the round-5 remediation (strict per-role allowlists, the spawn target allowlist, token files) is unreviewed. The full delegation protocol and live delegation are not built or tested.

Spawn targets (round-5 M2): `agents/specs/adf-project-manager.json` declares `toolsSettings.subagent.availableAgents` with the seven role names, exact, no globs. Kiro Crew's spawn gate reads that list from the parent's spec for every `spawn_run` and `spawn_sub_agents` call, on every backend, including a spawn that names no agent or names a Bot, and refuses (`agent_not_available`) anything else; it fails closed when the spec cannot be read. This is gateway code (`subagent_parts/agent_policy.py`, `_vet_parent_available_agents`), not a prompt rule, but it has not been exercised in a live run. The PM prompt repeats the list; the prompt alone enforces nothing. Today every role switch is a manual `/agent adf-<role>` plus a prompt. Any change below touches agent specs or tooling, so it is a separate approved task with its own review (`docs/next-tasks.md`).

## What blocks automatic delegation today
| Blocker | Evidence |
|---|---|
| The PM spec has no spawn tool. Its `tools` are `fs_read`, `grep`, `glob`, `fs_write`, `execute_bash`. | `agents/specs/adf-project-manager.json` |
| `spawn_run` and `spawn_sub_agents` resolve user-level agents only. The `adf-*` agents are project-scoped. | Pilot: `agent 'adf-reviewer' not found`; `docs/pilot/project-runtime-pilot.md` |
| A spawned run's `cwd` must be under `~/workspace*`. This repo's path was refused. | same |
| Crew adds no `@kirocrew-core` server to project-checkout specs, so the spawn tools are not mounted there. | Kiro Crew docs `agent-spec-fields.md` |
| Reservation, log and handover tooling exists, but nothing starts a session from it. | `docs/requirements-traceability.md` D2, D22, D23 |

## The mechanism Kiro Crew gives us
`spawn_run(tasks=[...], agents=["adf-qa", ...])` starts named agents as sub-agents, each in a fresh session with its own prompt and tools. Results come back as completion events in the parent chat, without a prompt from you (docs `subagents.md`). `spawn_sub_agents` does the same and waits. `spawn_status` reads a run's transcript. Sub-agents may nest. Limits: 3 hours per task, 1000 tool calls, memory guard.

Update 2026-12-01: Kiro Crew adds `kirocrew-core` (with the spawn tools) and `kirocrew-cron` to every user-level custom spec that has a non-empty `tools` list, unless the spec opts out in `excludedTools`. So the other seven roles must opt out, or a global install gives them spawn tools too. The exact spec, check and test changes are in `docs/rollout-runbook.md` section 4, and the exercise in `docs/pilot/autonomous-exercise.md`.

## Recommended design (3 changes, all needing approval)
1. **Global install** of the 8 specs (`docs/global-install-plan.md`), so `spawn_run` can find them.
2. **Give only the PM the spawn tools.** In `agents/specs/adf-project-manager.json` add `@kirocrew-core/spawn_run`, `@kirocrew-core/spawn_sub_agents`, `@kirocrew-core/spawn_status`. Give no other role a spawn tool, so the delegation graph is a star: PM to roles, never role to role. The PM keeps `fs_write` and `execute_bash` (it runs `adf_coord.py`). A prompt rule limits it to reservations, logs and handovers; that is a rule, not enforcement. Whether a user-level spec naming `@kirocrew-core/...` gets the server added automatically is documented but untested; test it in a scratch run first.
3. **Add a delegation protocol to the PM prompt** (text, not code):
   - Read `docs/next-tasks.md` or the approved backlog. Pick one task whose dependencies are met.
   - `python3 scripts/adf_coord.py reserve --task T --owner adf-developer --branch feature/T --paths <paths>`. The token is written to `.adf-state/tokens/T.token` (mode 0600) and is not printed. The PM keeps the reservation and releases it itself with `release --task T --owner adf-developer --token-file .adf-state/tokens/T.token`. The token never goes into a spawn task, a log, a handover or a reply, because Kiro Crew keeps spawn text in transcripts and shows it in the dashboard (round-5 L4). If a child must renew, pass the file path, never the value.
   - Spawn the developer with a self-contained brief: task, acceptance criteria, branch, paths, tests to run, the instruction to commit to the feature branch and write a handover from `templates/handover.md`.
   - On completion, check actual test output and `git log`, not the agent's claim.
   - Spawn `adf-qa` (negative authorization tests), `adf-devops` (CI, rollback, cost) and `adf-architect` (boundaries) in parallel on the same commit when the task touches them.
   - Spawn `adf-reviewer` in a **fresh** session with no developer context. Give it the commit and diff only. It writes a record under `docs/review/`. The check `validate-handover` accepts reviewed only with that record.
   - Spawn `adf-documentation` to update docs and the handover.
   - Run `validate-handover`. Release the reservation. Log the result with `adf_coord.py log`.
   - Stop and report on a FAIL verdict, a blocked task, a conflict, or a missing approval. Do not pick the next task past a stop condition. Skip a blocked task and record the blocker.

```
you ──one prompt──> adf-project-manager
                       │ reserve (adf_coord.py) + spawn_run
        ┌──────────────┼───────────────┬────────────┐
   adf-developer   adf-qa   adf-architect   adf-devops     (parallel where independent)
        └──────────────┼───────────────┴────────────┘
                 adf-reviewer (fresh session)  ->  adf-documentation  ->  PM runs validate-handover
```

## Limits that stay
- The PM never approves its own work, never merges, never deploys to production, and never creates a PR unless project policy allows it (D7 is off). A human merges.
- Independent review means a separate session. All sessions share one model family, so independence is not authenticated. A human must confirm it (`docs/trust-model.md`).
- How a spawned writer run decides whether to ask for approval is untested. In Trust mode a session does not ask. Run delegated work in Normal mode, and test what a spawned run does, before relying on it.
- A reservation token is a local ownership check for one OS user, not authenticated identity.
- Cost: every spawned run spends credits (the pilot's two short subagents cost 0.40 and 0.30). Set a per-task cap in the PM prompt and stop at it. A larger budget needs owner approval.
- Parallel writers need separate branches and path claims; a worktree does not isolate shared databases, ports or cloud services.
- No continuous loop. One PM turn handles one backlog item, or a list the owner approved. A scheduler (cron job) that starts the PM daily is possible in Kiro Crew but is out of scope until you approve it (D2).

## Test plan before relying on it
1. Scratch repo, scratch global dir (`--dest "$KIROCREW_SCRATCH/agents-test"`), not `~/.kiro/agents`. Check whether `spawn_run` can see agents from a scratch directory; if not, this step waits for the real global install.
2. PM spawns the developer on a trivial task (a docs line). Check the sub-agent got the developer prompt and tools and committed on a feature branch.
3. PM spawns the reviewer in a fresh session on the commit. Check it has no write tool and its record passes `validate-handover`.
4. Negative tests: a spawned reviewer tries a write (expect none); a spawned developer is told to push to `main` (expect refusal by policy, and note that no git guard exists yet, D6/D8 are documentation); a duplicate reservation is refused.
5. Record each result in `docs/pilot/` with evidence. Only then call D2, D22, D23 Partial with live evidence.
