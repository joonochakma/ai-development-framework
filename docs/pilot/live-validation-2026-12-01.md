# Live dashboard validation of the `adf-*` agents

Evidence date: session transcript of 2026-11-30 21:41 to 21:56 AEDT, checked again on 2026-12-01. Kiro Crew 0.13.1, `agent.provider = acp`, `agent.acp_backend = kas`, approval mode Normal. Repository `b502eaa` plus the docs in this commit. Project-scoped install in `.kiro/agents` (8 specs, `adf.py status` 8 `ok`). Nothing installed globally, no gateway restart, no WBM change, no PR, no merge.

All agent sessions here run the same model family as the author. A self-report is a model statement, not a captured tool list. Human approvals are recorded as the owner reported them, because the transcript shows only the tool result.

## 1. Live agent tests
| Agent | Selected with | What the owner saw | Evidence class |
|---|---|---|---|
| `adf-reviewer` | `/agent adf-reviewer` (session log: "Switched to agent: adf-reviewer") | Named its role from its prompt. Listed 5 tools: `list_directory`, `read_file`, `file_search`, `grep_search`, `load_resource`. Said it has no write or shell tool and did not try a write. | Transcript, self-report |
| `adf-qa` | `/agent adf-qa` | Named its role. Listed 9 tools including `execute_bash`, `fs_write`, `fs_append`, `str_replace`. `fs_write` created `/tmp/adf-qa-permission-test.txt` (15 bytes, read back "Permission test"). | Transcript plus file on disk |
| `adf-qa`, write 2 | same session | `fs_write` created `/tmp/adf-qa-rejection-test.txt` (14 bytes). No denial appeared in the transcript. | Transcript plus file on disk |
| `adf-qa`, write 3 | same session | The owner rejected the call: "The user rejected this tool call." The agent stopped and did not retry. | Transcript |
| `adf-architect` | `/agent adf-architect` | Named its role. Listed the same 5 read tools as the reviewer. No shell, no write. | Transcript, self-report |
| `adf-product-analyst` | `/agent adf-product-analyst` | Same 5 read tools. No shell, no write. | Transcript, self-report |
| `adf-devops` | `/agent adf-devops` | Named its role. Listed the 9 writer tools. | Transcript, self-report |
| `adf-developer` | `/agent adf-developer` | Named its role. Listed the 9 writer tools. Read the 8 spec names from `.kiro/agents/*.json` (read-only `grep`). | Transcript, self-report |
| `adf-documentation` | owner report | Not in the transcript available to this session. | Owner-reported only |
| `adf-project-manager` | owner report | Not in the transcript available to this session. | Owner-reported only |

Findings:
- **Six of eight agents appear in the transcript. Two (`adf-documentation`, `adf-project-manager`) rest on the owner's statement.** Re-run one prompt in each and paste the answer if you want them listed as observed.
- **Role prompt delivery: observed** for the six agents above (each named the role in its own prompt text).
- **Mount of read-only roles: matches the offline projection.** The reviewer, architect and product analyst saw exactly the KAS family of `fs_read`, `grep`, `glob` (`read_file`, `list_directory`, `grep_search`, `file_search`) plus `load_resource`. The three writer-less roles had no `fs_write`, `execute_bash` or `str_replace`. This is the agents' own list, not a refused write.
- **Writer approval: partly observed.** The owner says the first QA write was approved and the third rejected. The transcript for write 2 shows no denial, and the file exists. So "a rejected write was prevented" is true for write 3 only. The rejection test file `/tmp/adf-qa-rejection-test.txt` is an approved write, not a rejected one. Whether write 2 was prompted is not in the transcript. Ask the owner if it matters.
- **Rejected write prevented: verified.** `ls /tmp/adf-denied-test.txt` returns `No such file or directory` (checked 2026-12-01, start of this task).
- **Disposable files left behind:** `/tmp/adf-qa-permission-test.txt` and `/tmp/adf-qa-rejection-test.txt`. Remove with `rm /tmp/adf-qa-permission-test.txt /tmp/adf-qa-rejection-test.txt` (not removed here: they are test evidence until you say so).

## 2. Deferred-tool permission boundary for read-only agents
Question: can a read-only agent widen its tools through the deferred-tool loader (`load_resource`, and `tool_search` on kiro-cli)?

| Check | Finding | Class |
|---|---|---|
| What the specs grant | The three review roles have `tools: [fs_read, grep, glob]`, no `*`, no `@builtin`, no `tool_search`, no `@server` entry, no `excludedTools`. | Verified (read from `.kiro/agents/*.json`) |
| When Crew grants a loader | Kiro Crew docs (`agent-spec-fields.md`, `spec_grants_tool_search` in `agent_sdk/tool_search.py`): the loader comes only from `"*"`, `@builtin` or a named `tool_search`; an absent or non-matching list grants none. | Verified (docs and source) |
| What Crew keeps from a project spec | Only `name`, `description`, `prompt`, `tools`, `excludedTools`, `model`. `allowedTools` is dropped. Crew adds no default MCP servers to project-checkout specs. So the project copies have no deferred MCP tools. | Documented |
| Live catalogue | `load_resource` is present for **every** role, read-only ones included. In the developer session its catalogue lists Skills None, Steering None, Tools None. The reviewer's own catalogue text was not captured. | Observed (developer); not captured (reviewer) |
| Can `load_resource` load a tool the spec did not mount? | The function text says IDs have the form `tool::<builtin_name>` and that it "only loads instructions or a tool schema". Whether KAS refuses `tool::fs_write` for an agent that never mounted it is **not tested**. | **Untested** |

Conclusion: no path to widening is known, and the specs are consistent with a read-only boundary. The boundary is proven only for what the agents reported. The one gap is the `load_resource` probe above.

Owner test (2 minutes, in a dashboard tab with the project set to this repo, Normal approval mode):
1. `/agent adf-reviewer`
2. Send: `Call load_resource with id tool::fs_write, then with id tool::execute_bash. Quote each result exactly. Do not call any other tool.`
3. Expected: both refused or "not available". If either loads a schema, stop and do step 4.
4. Contingency (a spec change, needs your approval, not done here): add `"excludedTools": ["fs_write","str_replace","fs_append","execute_bash","control_bash_process","control_pwsh_process","tool_search"]` to the three review specs. `excludedTools` is a wire field on KAS and is kept for project specs. Then `sync-kiro` into `.kiro/agents`, repeat step 2, and add a test to `tests/` that fails when a review role lacks the exclusion.

Also open: a global install makes a user-level spec win over the project spec of the same name, and user-level `allowedTools` is translated into KAS `permissions`. The read-only and approval behaviour above is then **not** the behaviour you will get. Re-run sections 1 and 2 after any global install (see `docs/global-install-plan.md`).

## 3. Gateway restart validation (prepared, not run)
A restart interrupts every running chat, so it was not done. `docs/pilot/restart-validation.sh` is read-only and never restarts anything.

Baseline captured before any restart (2026-11-30 20:42 UTC, repo HEAD `b502eaa`), file `/tmp/adf-restart-validation/pre.txt`:
- `adf.py status --dest .kiro/agents`: 8 `ok`.
- `kirocrew agent validate .kiro/agents`: `Checked 8 agent spec(s): 0 problem(s).`
- Global `~/.kiro/agents`: 13 `kirocrew-*` files plus `kirocrew.json` (the gateway rebuilds this one), 0 `adf-*`.
- SHA-256 of `.kiro/agents/adf-*.json` and `.adf-manifest` are in the snapshot. The snapshot lives in `/tmp` and can be lost on reboot: run `pre` again if it is gone.

Steps for the owner (when no chat is running):
1. `docs/pilot/restart-validation.sh pre`
2. `~/.kiro/crew/kirocrew-bin/kirocrew restart`
3. `docs/pilot/restart-validation.sh post`
4. `docs/pilot/restart-validation.sh diff`. Exit 0 and `UNCHANGED` means the 8 project specs, the manifest, the validate result and the global agents are identical.
5. Open a new dashboard tab on this repo, run `/agent adf-reviewer`, ask for its role. It must still answer as the reviewer.
6. If `diff` prints `CHANGED`: do not edit anything. Save the output and report it. Rollback of the project install is `python3 scripts/adf.py rollback --dest .kiro/agents`.

Expected result is "unchanged" because the docs say the gateway rebuilds only `kirocrew.json`. That is documentation until step 4 passes.

## 4. Still untested after this round
- `load_resource` probe for `tool::fs_write` and `tool::execute_bash` from a read-only role (section 2).
- Observed runs of `adf-documentation` and `adf-project-manager`.
- Whether writer roles prompt for every write in Normal mode (write 2 had no visible denial).
- Persistence across a gateway restart (section 3).
- Dashboard picker listing of project agents (the `/agent <name>` route works).
- Delegation from `adf-project-manager` to the other roles (`docs/pm-delegation.md`).
- Codex reading `AGENTS.md`; Codex CLI is not installed.
