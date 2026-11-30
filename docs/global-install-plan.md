# Plan: global install of the `adf-*` agents into `~/.kiro/agents`

Status: PLAN ONLY. **Superseded for commands by `docs/rollout-runbook.md` section 3, and blocked until its section 4 (spawn boundary) is done: a global install of the current specs would give every role Crew's spawn tools.** Not executed. Needs the owner's explicit approval. It also needs the live checks in `docs/pilot/live-validation-2026-12-01.md` section 2 to pass first. The install tool, its backups and rollback are in `docs/install-rollback-macos.md`; this file adds the decision, the order of steps and the checks.

## Why do it, and why not
| Need | Project scope (today) | Global |
|---|---|---|
| `/agent adf-<role>` in a dashboard chat whose project is the repo | works | works |
| A chat on another project (for example WBM) | not visible | visible |
| `spawn_run` / `spawn_sub_agents` naming an `adf-*` agent (needed for PM delegation) | refused: `agent 'adf-reviewer' not found` (user-level only) | works (untested) |
| `kirocrew chat --agent`, chat channels (iMessage, Telegram, Slack) | not visible | visible |
| Blast radius | one repo | every chat on this machine |

Recommendation: do not install globally until you want delegation (`docs/pm-delegation.md`) or WBM sessions to use the roles. Project scope covers single-repo work today.

## Behaviour change to expect (read before approving)
Per Kiro Crew docs (`agent-spec-fields.md`), a user-level spec wins over a project spec of the same name, and Crew shows a session-start notice. Project specs keep only `name`, `description`, `prompt`, `tools`, `excludedTools`, `model`. A user-level spec also keeps `allowedTools`, which KAS translates into `permissions`. So after a global install:
- The five writer roles list only `fs_read`, `grep`, `glob` in `allowedTools`. Writes and shell commands may start asking for approval even in a mode where they did not, or the reverse. This is not tested.
- The read-only roles' boundary needs a second check (it may rest on `permissions` instead of the mount).
- The project copies in `.kiro/agents` are shadowed. Keep them only if you want the fallback. Two copies can drift: always run `sync-kiro` to both from the same commit.

## Preconditions
1. Owner approval for the global install, in writing in the task or chat.
2. Repo at a reviewed commit: clean tree, equal to `origin/feature/framework-v1`; `python3 -m unittest discover -s tests` and `python3 scripts/adf.py check` pass; `python3 scripts/adf.py scan` exit 0 (Gitleaks is installed on this machine).
3. `docs/pilot/live-validation-2026-12-01.md` section 2 probe done, with the contingency applied if it failed.
4. No chat is running that you cannot interrupt (the gateway may need a restart to see new user-level agents; see `docs/pilot/restart-validation.sh`).
5. Backup space for `~/.kiro/agents` (14 specs and a lock file, small).

## Steps
1. `cd <repo> && git status -sb && git rev-parse HEAD origin/feature/framework-v1` (equal, clean).
2. Back up: `cp -Rp ~/.kiro/agents ~/.kiro/agents-backup-$(date +%Y%m%d-%H%M%S)`. Confirm with `diff -r`. Keep it until the pilot ends.
3. Record a baseline: `shasum -a 256 ~/.kiro/agents/* > /tmp/agents-global-before.txt` (the lock file may be skipped).
4. Dry run: `python3 scripts/adf.py install-kiro --dest ~/.kiro/agents --dry-run`. Expect 8 `create` and nothing else. Stop on `conflict` or `blocked`.
5. Install, no `--force`: `python3 scripts/adf.py install-kiro --dest ~/.kiro/agents`. Keep the terminal open until it ends.
6. Check: `python3 scripts/adf.py status --dest ~/.kiro/agents` (8 `ok`); `kirocrew agent validate ~/.kiro/agents` (judge only the 8 `adf-*` lines); re-hash and compare: only 8 new files and `.adf-manifest` differ, all `kirocrew-*` files identical.
7. Visibility: a new chat on a project that is not this repo: `/agent adf-reviewer` works.
8. Re-run the live tests of `docs/pilot/live-validation-2026-12-01.md` sections 1 and 2 against the global copies: reviewer has no write tool; reviewer `load_resource` probe is refused; QA write asks for approval in Normal mode; a rejected write leaves no file.
9. Restart check with `docs/pilot/restart-validation.sh` (global files unchanged after a restart).
10. Decide about the project copies: keep as fallback, or `python3 scripts/adf.py rollback --dest .kiro/agents` to avoid two copies.

## Stop and rollback rules
- Stop at any `conflict`, `blocked`, validate problem, unexpected change to a `kirocrew-*` file, or a read-only role that can write.
- Roll back: `python3 scripts/adf.py rollback --dest ~/.kiro/agents --dry-run`, then without `--dry-run`. It refuses if you edited a file since the install. Do not `rm ~/.kiro/agents/adf-*.json`.
- Last resort: restore from the step-2 backup (`diff -r` first).
- Do not kill the process during the install (open findings R4-01, R4-02 in `docs/next-tasks.md`). Do not use `--force`.
- No Codex step here: the Codex CLI is not installed.

## Not covered
Other users on this Mac, other machines, the kiro-cli backend (not installed), and any change to a `kirocrew-*` spec. Keep `~/.kiro/agents/kirocrew.json` out of scope: the gateway rebuilds it.
