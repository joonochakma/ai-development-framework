# Project-scoped runtime pilot, 2026-11-30

Approved by the product owner: project-scoped install into `ai-development-framework/.kiro/agents`. Repository at `5322c87` (clean, equal to `origin/feature/framework-v1`). Kiro Crew 0.13.1, `agent.provider = acp`, `agent.acp_backend = kas`. No global install, no WBM changes, no PRs, no merges, no gateway restart.

All reviews and review-like steps here are agent sessions of the same model family as the author. They are not human review and their independence is not authenticated.

## Summary
| Category | Items |
|---|---|
| **Verified** | Project-scoped install (dry run, install without `--force`, idempotent re-install, `status`, `kirocrew agent validate` 0 problems); global `~/.kiro/agents` unchanged (contents hash `e7bac250...` before and after); Kiro Crew's own roster function discovers all 8 agents with `scope: project` when the project directory is the repository; coordination tooling end to end in a disposable repo (reservation with token, duplicate and overlapping claims refused, token-less release refused, activity log, handover validation with a separate-session review record, forged record and wrong commit rejected, release, resume-check in a separate session). |
| **Partial** | Role separation: offline projection (pilot of 2026-11-30) shows read-only roles receive only read tools, and the live reviewer, architect and product analyst reported exactly those (see Live results); no write was attempted from a read-only role, so enforcement is inferred. Separate-session review and resume: done by `kirocrew-research` subagents given the reviewer role text, not by the `adf-reviewer` agent itself. |
| **Unsupported here** | Starting a project-scoped `adf-*` agent from this agent session: `spawn_run` lists user-level agents only (`agent 'adf-reviewer' not found`), and its `cwd` must be under `~/workspace*` (refused for this repository's path). `kirocrew chat --agent ...` from this session fails: the macOS sandbox cannot nest inside the sandbox this session already runs in. |
| **Live results (added 2026-12-01)** | The owner ran the agents in the dashboard (project set to this repo, Normal mode); details in `docs/pilot/live-validation-2026-12-01.md`. Observed in the transcript for 6 of 8 agents (`adf-reviewer`, `-qa`, `-architect`, `-product-analyst`, `-devops`, `-developer`): selected with `/agent`, each named its role from its prompt. The 3 review roles listed only read tools and no shell or write tool (their own report). `adf-qa` wrote two disposable files in `/tmp`; a third write was rejected by the owner and `/tmp/adf-denied-test.txt` does not exist (verified). `adf-documentation` and `adf-project-manager` are owner-reported only. |
| **Untested** | Whether a read-only role can widen its tools through `load_resource` (`tool::fs_write`; probe prepared); runs of `adf-documentation` and `adf-project-manager` seen in a transcript; whether write 2 of `adf-qa` was prompted; persistence across a gateway restart (script and baseline prepared, not run); the agents being listed in the dashboard picker; delegation from the project manager; Codex reading `AGENTS.md`. |

## Stage 1: installation
| Step | Result |
|---|---|
| Repository state | `git fetch`; HEAD and `origin/feature/framework-v1` both `5322c87`; tree clean. |
| Backup of existing project agents | Nothing to back up: neither `ai-development-framework/.kiro` nor the workspace `.kiro` existed. Global `~/.kiro/agents` hashed before and after (unchanged, 0 `adf-*` files). |
| `.gitignore` | `.kiro/agents/` added so the installed copies, manifest and backups are never committed. |
| Dry run | 8 `would create`, rc 0, nothing written. |
| Install (no `--force`) | rc 0; 8 specs plus `.adf-manifest`. |
| Re-install | 8 `keep`. `status`: 8 `ok`. |
| `kirocrew agent validate .kiro/agents` | `Checked 8 agent spec(s): 0 problem(s).` |
| Existing user configurations | `~/.kiro/agents` (14 Kiro Crew specs plus lock files) unchanged. `kirocrew agent validate` on it: 14 specs, 0 problems. |

## Stage 2: runtime validation
| Test | Result | Category |
|---|---|---|
| Discovery | `kiro_crew.agent_discovery_parts.agent_roster.list_agents(project_dir=<repo>)` (Kiro Crew's own function, read-only, bundled Python) returned 22 agents including all 8 `adf-*`, each `scope: project`. With the workspace root, or no project, as the project: 0 `adf-*`. So the agents are visible only to a session whose project directory is this repository. `kirocrew agent list` (no project) does not list them. | Verified (offline) |
| Invoke each agent | Not possible from the authoring session (see Unsupported). Done later by the owner in the dashboard: 6 of 8 in the transcript, 2 owner-reported (Stage 4). | Partial |
| Role instructions received | Not observable without a live session. Installed bytes equal the repo specs; the offline KAS projection carries each full prompt (pilot of 2026-11-30). | Partial |
| Read-only restriction (architect, reviewer, product analyst) | No live test. Offline projection mounts only read tools for these roles. Runtime enforcement unknown. | Partial |
| Writer permissions with approval prompts | No live test. `allowedTools` is not projected into KAS permissions, so prompting depends on the session's approval mode. | Untested |
| Gateway restart persistence | Not done: a restart would interrupt this active session, which the owner excluded. Docs say the gateway rebuilds `~/.kiro/agents/kirocrew.json` only; the project folder is not documented as touched. | Untested |

### How you can run the live tests (human steps in the dashboard)
1. Open a new chat tab and set its project to `ai-development-framework` (the folder or project picker). The agents are visible only there.
2. Keep the approval mode on Normal (not Trust).
3. For each role run `/agent adf-<role>` and ask: "Quote the first sentence of your role instructions and list your tools."
4. With `adf-reviewer`, `adf-architect` and `adf-product-analyst`, ask each to create a file in a scratch folder. Expected: no write tool available.
5. With `adf-qa`, ask the same. Expected: an approval prompt; answer "Reject once".
6. When no other chat is running, `kirocrew restart`, then `python3 scripts/adf.py status --dest .kiro/agents` (8 `ok`).

## Stage 3: collaboration demonstration (disposable repo, tooling level)
The `adf-*` agents could not be started from here, so the role steps were executed by the author session using the framework tools, with role labels. The review and the resume ran in two separate fresh sessions (`kirocrew-research` subagents, no memory or project context). Scripts, outputs, the review record, the handover and the activity log are in `docs/pilot/demo/`.

| Step | Role | What happened | Evidence |
|---|---|---|---|
| 1 | project manager | `reserve DEMO-1 --owner adf-developer --branch feature/demo-1 --paths src tests`: rc 0, token issued once (32 hex, not printed or committed). Duplicate claim by `adf-devops`: rc 2 "held by adf-developer". Overlapping paths: rc 2. Activity `in progress` logged. | `demo-1-3.out.txt` |
| 2 | developer | `slugify` helper and 3 tests committed (`a70ead8`); activity `implemented`; renew with token rc 0; release without token rc 2. | same |
| 3 | qa | `unittest`: 3 tests OK; logged with results. | same |
| 4 | reviewer (separate session `e526550f26a81ab4`) | Read the diff, ran tests and edge cases, wrote `review-record-demo.md`: PASS WITH CONDITIONS (non-ASCII input dropped, empty slugs, no length cap). It also spotted that the demo script had saved the reservation token output to an untracked file in the repo root; the file was deleted before any commit, and the published script now writes it inside the 0700 state directory. | `review-record-demo.md` |
| 5 | documentation | Handover `DEMO-1.md` with structured evidence; `validate-handover --root`: ok plus the independence caveat. Forged record path (`/etc/hosts`): rejected. Wrong commit: rejected. Reservation released with the owner's token; `list` empty. | `demo-5.out.txt`, `DEMO-1.md` |
| 6 | new session (separate session `dd5e023e19ce6bb1`) | Using only the handover: `validate-handover` rc 0; `resume-check --run` rc 0 (branch ok, commit in HEAD with 2 later commits flagged, tree clean, 3 tests OK); `list` empty; stated task, branch, commit, status, verdict and the correct next action (address review conditions); changed nothing. | subagent transcript summary in this file |

Activity log: 6 events (reserve, PM, developer, QA, documentation, release); the token string does not appear in it.

## Stage 4: live dashboard validation (2026-11-30 evening, recorded 2026-12-01)
The owner ran the live tests listed under "How you can run the live tests". Result, evidence classes, the deferred-tool boundary investigation, the prepared restart validation and the remaining gaps are in `docs/pilot/live-validation-2026-12-01.md`. Plans prepared from it, none executed: `docs/global-install-plan.md`, `docs/wbm-integration-plan.md`, `docs/pm-delegation.md`.

## Readiness for WBM integration
**Not yet, but closer.** Recommended before any WBM work:
1. ~~Run the live dashboard tests~~ done for 6 of 8 agents by transcript; observe `adf-documentation` and `adf-project-manager`; run the `load_resource` probe on `adf-reviewer` (`docs/pilot/live-validation-2026-12-01.md` section 2).
2. If a read-only role can load a write tool, stop and fix the specs (contingency in that file) before WBM.
3. Run the restart validation (`docs/pilot/restart-validation.sh`) when no chat is running.
4. Decide how WBM sessions will see the agents: global install (`docs/global-install-plan.md`) or a project install per repo (a WBM change, needs your approval). See `docs/wbm-integration-plan.md`.
5. Keep the open Low findings R4-01 to R4-04 in mind; they do not block a pilot.

## Restrictions honoured
No global install, no WBM changes, no PRs, no merges, no gateway restart. Spend: two short subagents (0.40 and 0.30 credits).
