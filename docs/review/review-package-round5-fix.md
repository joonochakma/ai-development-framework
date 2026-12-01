# Focused re-review package: round-5 fixes

Status: NOT YET REVIEWED. Review commit: `939af8c` (`939af8c10b76a168cec1943c2928c4481c869c85`) on `feature/framework-v1`, base `7c131b2`. Later commits only add this package and the handover. Author: the default `kirocrew` agent in dashboard chat `chat-5-1796028900`.

Scope: ONLY the three Medium findings of round 5 (M1, M2, M3) and the permission rules changed for them (plus L3, because it changes `allowedTools`). Not a full framework audit: do not review installer, rollback, redaction or coordination code beyond `boundary_errors`, `preflight`, `adf_probe.py`, the PM spec and the token-file functions. Findings outside that scope go to a "seen, not reviewed" list.

## What changed (`git diff 7c131b2 939af8c`)
| File | Change |
|---|---|
| `scripts/adf.py` | `boundary_errors` rewritten around `ROLE_POLICY` (exact per-role allowlists), `SPAWN_TARGETS`, `DELEGATOR_TOOLS_SETTINGS`, `AUTO_APPROVABLE_CREW`; `toolsSettings` added to `ALLOWED`; new `preflight` command (`_snapshot`, `_repo_clean`) |
| `agents/specs/adf-project-manager.json` | `toolsSettings.subagent.availableAgents` = the seven roles; `@kirocrew-core/spawn_status` added to `allowedTools`; prompt: target list, no `kirocrew`, no token in spawn text |
| `scripts/adf_probe.py` | new: non-destructive write probe |
| `scripts/adf_coord.py` | token files (`write_token_file`, `read_token_file`, `discard_token_file`, `default_token_path`, `--token-file`, `--print-token`) |
| `tests/test_boundary.py`, `tests/test_round5.py`, `tests/test_coord.py` | 39 + 16 + 8 tests for the above |
| `docs/pilot/verify_spawn_targets.py`, `.out.txt`, `project_wire.round5.out.txt`, `mutate_r5.py`, `.out.txt` | offline evidence |
| `docs/trust-model.md`, `docs/review/review-record-5*.md`, `docs/pilot/round5-runtime-tests.md` | records, control table, prepared runtime tests |

## Claims to challenge
1. **M1.** No `tools`, `allowedTools` or `excludedTools` entry outside the role's exact allowlist passes `check()`. Try globs, case folding, padding, Unicode look-alikes, `@builtin`, `@subagent`, `use_subagent`, `invoke_sub_agent`, `*`, duplicate entries, non-string entries, unknown role names, `mcpServers` in any shape, `includeMcpJson` truthy values, `toolsSettings` on a non-PM role. Compare with Crew's matching rules: `agent_sdk/mcp_refs.py` (`entry_reaches`, `_glob_hits`), `acp/kas_subagent_targets.py` (`_selects_subagent_tool`), `acp/default_crew_servers.py` (`opted_out`, `_references`). Is any legitimate spec now rejected?
2. **M2.** Kiro Crew's spawn gate refuses any target not in the PM's `toolsSettings.subagent.availableAgents`, for `spawn_run` and `spawn_sub_agents`, including a spawn with no agent named, a `crew` (Bot) spawn, and the queued/drained path; it fails closed on an unreadable spec. Correction (review 6): the gate vets only the target agent name. It does NOT restrict a `backend` or `model` override; only the PM prompt and Crew's refusal of a backend that is not installed stand there. Read `subagent_parts/agent_policy.py` (`_vet_parent_available_agents`, `parent_template_spawn_policy`), `subagent_parts/spawn_allowlists.py`, and where `spawn_impl` calls them. Rerun `docs/pilot/verify_spawn_targets.py` with the bundled Python. The round-5 reviewer read that `availableAgents` covers only the native sub-agent tool; the author reads the 0.13.1 source the other way: decide.
3. **M3.** `preflight` is read-only on `--dest`, fails on every listed condition, and its baseline catches a change to any file in the folder (including `kirocrew*.json`). `adf_probe.py` creates and removes exactly one new file and never touches an existing one. The author states plainly that neither prevents a write; check that no document claims otherwise.
4. **L3.** Auto-approving `@kirocrew-core/spawn_status` for the PM adds no capability beyond what `tools` already grants, and `spawn_run` / `spawn_sub_agents` can never be auto-approved. Check the KAS projection in `project_wire.round5.out.txt` and `mcp_tools/spawn_parts/listing.py`.
5. **Docs.** No document calls a prompt rule enforced. Check `docs/trust-model.md` "Delegation boundary" and `docs/review/review-record-5-disposition.md` "Boundaries that cannot be technically enforced today".

## Commands (QA session)
With `PYTHONDONTWRITEBYTECODE=1`, in a `git archive` copy of `939af8c` outside the repo:
```
python3 -m unittest discover -s tests            # expect 190 OK
python3 scripts/adf.py check                     # expect ok
python3 scripts/adf.py scan                      # Gitleaks if installed
BP=/Applications/KiroCrew.app/Contents/Resources/backend-dist/kirocrew-backend-arm64/bin/python3.12
$BP docs/pilot/verify_spawn_targets.py "$PWD"    # expect RESULT: TARGETS RESTRICTED
$BP docs/pilot/verify_default_servers.py "$PWD"  # expect RESULT: BOUNDARY HOLDS
$BP docs/pilot/project_wire.py "$PWD"            # compare with project_wire.round5.out.txt
KIROCREW_SCRATCH=<scratch dir> python3 docs/pilot/mutate_r5.py "$PWD"   # expect no survivors; add your own mutants
```
Then mutate specs in the copy and report any that pass `check()` but should not.

## Rules
Do not modify the repository, install globally, restart the gateway, touch a WBM repository, push, open a PR or merge. Use a fresh dashboard chat for each session (NOT `chat-5`, `chat-6` or `chat-7`), project `ai-development-framework`, Normal approval mode. Write nothing in the repo; the author records your reply as `docs/review/review-record-6.md` (reviewer) and `review-record-6-qa.md` (QA). End with `Verdict: PASS`, `PASS WITH CONDITIONS` or `FAIL` for `939af8c`. All sessions share one model family: this is not human review and independence is not authenticated.

Session A (new tab, `/agent adf-reviewer`): `Focused re-review of commit 939af8c on feature/framework-v1. Read docs/review/review-package-round5-fix.md and follow its scope and rules exactly. You are read-only. Check claims 1 to 5 against the code and the Kiro Crew source it cites. Report findings by severity with evidence, list what you could not verify, and end with a Verdict line for 939af8c.`

Session B (new tab, `/agent adf-qa`): `Focused QA of commit 939af8c on feature/framework-v1. Read docs/review/review-package-round5-fix.md and follow its scope and rules exactly. Run its commands in a git archive copy outside the repository, try to defeat claims 1 to 4 with your own spec mutations and mutants, report exact command output, and end with a Verdict line for 939af8c.`
