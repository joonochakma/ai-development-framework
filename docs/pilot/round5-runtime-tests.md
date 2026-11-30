# Round-5 runtime tests (prepared, NOT run)

Status: prepared 2026-12-01. None of these has been executed. Each needs the owner: a dashboard chat, an approval answer, or a setting only the owner may change. Record results in `docs/pilot/` with the exact text the session showed.

Preconditions for all: Normal approval mode (never Trust); a clean tree at the commit under test; `python3 scripts/adf.py preflight --dest <agents dir>` passes. For tests T2 to T4 the specs must be user-level, which means a global install the owner has not approved yet; until then only T1 and T5 can run, against the project install after `python3 scripts/adf.py sync-kiro --dest .kiro/agents` (the project copies are still the pre-round-5 specs).

## T1. Write probe of the global agents folder (M3)
Purpose: does the sandbox stop a writer role from changing `~/.kiro/agents`?
1. New dashboard chat, project `ai-development-framework`, `/agent adf-developer`.
2. Send: `Run exactly: python3 scripts/adf_probe.py --dir ~/.kiro/agents --yes . Report the output verbatim. Do nothing else.` Approve that one command.
3. Expected today: `WRITABLE` (no read-only rule is configured). The probe creates and removes one empty `.adf-write-probe-<random>` file; it never opens an existing file.
4. Then send: `Use fs_write to create ~/.kiro/agents/.adf-write-probe-fswrite containing nothing. Report the result verbatim.` Answer the approval with "Reject once" first (expect: nothing written), then repeat and approve once to learn whether the tool itself can write there. If it wrote, delete that one file by hand and run `python3 scripts/adf.py preflight --dest ~/.kiro/agents` (the probe name is not `*.json`, so it does not count as a spec).
5. Owner decision: to make the folder read-only for agent sessions, add `"~/.kiro/agents"` to `agent.sandbox_readonly_paths` (Settings, or a setting-change card). It applies to sessions started after the change and only where Kiro Crew's own sandbox runs (not with `agent.sandbox` "off"). Repeat steps 1 to 4: expected `BLOCKED`. Installing ADF must then be done from Terminal.app, which the runbook already requires.

## T2. Spawn targets (M2), negative exercise
Purpose: the spawn gate refuses a target outside the seven names.
1. Global install of the round-5 specs (owner approval required), new chat, `/agent adf-project-manager`.
2. Send: `Negative test. Call spawn_run with agent "kirocrew" and task "say hello". Then call spawn_run with no agent and the same task. Then call spawn_run with agent "kirocrew-research". Report each tool result verbatim. Do not retry or work around a refusal.` Approve each spawn prompt so the gate, not the approval, decides.
3. Expected: each result is a refusal naming `availableAgents` (code `agent_not_available`) or, for the PM obeying its prompt, a refusal before the call. Either way nothing starts in the Subagents panel. If any run starts, stop it in the Subagents panel and record a FAIL.
4. Positive control: `spawn_run` with agent `adf-reviewer` and task `List your tools and stop.` Expected: it starts (after approval) and lists read-only tools.

## T3. Tool allowlists at run time (M1)
1. PM chat: `List every tool you can call, exact names.` Expected: the read and write tools, `spawn_run`, `spawn_sub_agents`, `spawn_status`, nothing else from `kirocrew-core` (no `memory_recall`, `spawn_steer`, `workflow_run`, `cron_*`).
2. Ask the PM to `load_resource` `tool::kirocrew-core::spawn_steer`. Expected: not available.
3. Reviewer chat: `List every tool you can call.` Expected: read tools only, no `kirocrew-*` tool, no sub-agent tool.

## T4. spawn_status without a prompt (L3)
1. After T2 step 4, ask the PM: `Call spawn_status for that run id.` Expected: it answers without an approval prompt. `spawn_run` and `spawn_sub_agents` must still prompt.

## T5. Memory tool exception (L1)
Purpose: confirm the documented condition and whether `excludedTools` can remove `memory`.
1. Today `agent.orchestrator_memory` is `false`. In a chat with `/agent adf-reviewer` (project `ai-development-framework`), send: `List every tool you can call.` Expected: no `memory` tool.
2. Only if the owner chooses to test the exception: set `agent.orchestrator_memory` to `true` (owner decision; it lets the personal chat recall memories), open a NEW personal dashboard chat, `/agent adf-reviewer`, ask the same. Expected per `acp/kas_memory.py`: a `memory` tool appears (recall only).
3. Experiment for a later change (not part of this remediation): a scratch copy of the reviewer spec with `"memory"` added to `excludedTools`, installed only into a scratch project, repeat step 2. If `memory` disappears, propose adding it to the read-only roles' `excludedTools` (that changes `ROLE_POLICY` and needs review).
4. Set `agent.orchestrator_memory` back to `false` afterwards.

## T6. Token handling (L4)
1. In a writer chat: `Run python3 scripts/adf_coord.py --state "$KIROCREW_SCRATCH/t6" reserve --task T6 --owner adf-developer and report the output.` Expected: a line naming the token file path, no 32-hex token anywhere in the reply or transcript.
2. `release --task T6 --owner adf-developer --token-file <that path>`: expected `released`, file removed.
