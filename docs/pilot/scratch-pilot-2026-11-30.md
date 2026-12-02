# Scratch pilot, 2026-11-30

Repository commit tested: `9ee9fc3` (branch `feature/framework-v1`, equal to `origin/feature/framework-v1`, tree clean). Code is unchanged since `b57985d`. Everything below ran in scratch directories. `~/.kiro/agents` was not touched: the hash of its file contents (`cd ~/.kiro/agents && find . -type f -exec shasum -a 256 {} + | sort | shasum -a 256`) was identical before and after (`e7bac250...`). The scripts and their outputs are next to this file (`pilot-stage2.sh`, `pilot-stage2b.sh`, `project_kas.py`, `*.out.txt`; paths replaced by variables). Set `ADF_REPO` and `ADF_SCRATCH` to run them. No PRs, no merges, no WBM changes, no installs.

Reviews behind this pilot are agent-session reviews of the same model family as the author (rounds 1 to 4). They are not human review and their independence is not authenticated.

## Stage 1: preflight
| Check | Result |
|---|---|
| Repo clean and equal to remote | Yes. `git fetch`, then local HEAD and `origin/feature/framework-v1` both `9ee9fc3`. |
| Gitleaks available | Yes: `/opt/homebrew/bin/gitleaks`, version 8.30.1. It was not installed when rounds 3 and 4 ran; it was not installed by this pilot. |
| Gitleaks on git history (`scripts/adf.py scan`, repo `.gitleaks.toml`) | 0 leaks. A second run without the repo config also found 0 in history. |
| Gitleaks on working-tree files (`--no-git`) | First run: 2 findings, both inside git-ignored, untracked `tests/__pycache__/*.pyc` files (rules `twilio-api-key` and `generic-api-key`, reported with `--redact`). They are compiled copies of the synthetic strings the tests assemble at runtime. No tracked file was flagged. After deleting the generated `__pycache__` folders: 0 findings. No credential value was printed or stored in this report. |
| Tests | 127 run, 127 OK. |
| `adf.py check` | `ok`. |
| `kirocrew agent validate agents/specs` | `Checked 8 agent spec(s): 0 problem(s).` |

Notes: the Gitleaks run is the first real execution of `scripts/adf.py scan` and of `.gitleaks.toml`. It shows the flags are accepted by 8.30.1 and that the scanner detects synthetic strings in compiled files. It says nothing about secrets Gitleaks has no rule for. Running the tests recreates `__pycache__`; scan with `PYTHONDONTWRITEBYTECODE=1` or delete those folders first.

## Stage 2: scratch installation (exact commands in `docs/pilot/pilot-stage2.sh` and `pilot-stage2b.sh`)
Setup: a scratch agents directory holding `kirocrew.json` (synthetic stand-in), `my-agent.json`, `README.txt`, and a user-owned `adf-custom.json`; a scratch project holding a user `AGENTS.md`.

| Test | Result |
|---|---|
| Explicit `--dest`, `--dry-run` | rc 0; directory unchanged. |
| Install | rc 0; 8 `adf-*.json` created, plus `.adf-manifest`. Installed bytes equal the repo specs. |
| `kirocrew agent validate` on the 8 installed copies | `Checked 8 agent spec(s): 0 problem(s).` (Validating the whole scratch directory reported 1 problem: my synthetic `kirocrew.json` fixture has an unknown field. That is the fixture, not ADF.) |
| `status` | all 8 `ok`, rc 0. |
| Repeat install | all `keep`; manifest history stays at 1 entry. |
| `sync-kiro` with no change | all `keep`; user-owned `adf-custom.json` reported `blocked` (never touched), rc 0. |
| `sync-kiro` after a changed spec (copy of the repo with a modified `adf-qa` description) | `update` for that file only; `rollback` restored the exact original bytes. |
| `sync-kiro` prune | an ADF-installed stale spec was removed; `adf-custom.json` was not. `rollback` chain: first level restored the stale file, second removed the 8 installs. |
| Unrelated files after the whole chain | `kirocrew.json`, `my-agent.json`, `README.txt`, `adf-custom.json` and the project `AGENTS.md`: SHA-256 identical to before. |
| Existing config: user-edited `adf-qa.json` | `install` rc 2, nothing written, edit kept. `install --force` rc 0 with a backup. `rollback` restored the user edit (rc 0). A later `rollback --force` removed the rest. |
| Codex file: existing user `AGENTS.md` | `install-codex` rc 2, file untouched. `--output AGENTS.adf.md` rc 0, original untouched (73-line generated file). `--force` backs up to `AGENTS.md.bak-<stamp>`. |
| Unsafe destinations | symlink destination rc 2; a regular file as destination rc 2; no traceback. |

`rollback` leaves an empty-history `.adf-manifest` and the `.adf-backup/` folder behind. They are harmless and removable by hand after you have checked the backups.

## Stage 3: runtime readiness
Facts read from this machine and from the Kiro Crew docs shipped with the app (`/Applications/KiroCrew.app/.../kiro_crew/docs/`, version 0.13.1):

| Item | Finding |
|---|---|
| Kiro Crew version | 0.13.1 (`kirocrew status`: gateway running, version aligned). |
| Active backend | `agent.provider = acp`, `agent.acp_backend = kas` (read with `kirocrew config get`). |
| Spec locations | JSON or markdown specs in `~/.kiro/agents/` or a project's `.kiro/agents/`. "Drop a new JSON or markdown file into `~/.kiro/agents/` and it appears automatically" (docs `agents.md`). ADF writes JSON, which works on both `kas` and the `kiro` (kiro-cli) backend. |
| How to invoke | Dashboard: agent selector or `/agent <name>`; Slack `!ta <name>`; per cron job; the `spawn_run` `agent` parameter takes a spec name. A name no agent answers to is refused. **Customize, Custom agents** lists them. All from docs, not executed. |
| kiro-cli | Not installed (`kiro-cli` not found). `/usr/local/bin/kiro` is the Kiro IDE launcher (version 1.5.49), a different program. |
| Codex CLI | Not installed. |
| Gateway rewrite | Docs: the gateway rebuilds `~/.kiro/agents/kirocrew.json` on every start. Nothing says it touches other files. Not tested after an ADF install. |

Offline projection (`docs/pilot/project_kas.py`, run with the app's bundled Python; it calls Kiro Crew's own `to_client_custom_agent` and writes nothing). This shows what Crew sends to the KAS engine, not what KAS enforces:

| Role | Tools Crew sends to KAS |
|---|---|
| `adf-architect`, `adf-reviewer`, `adf-product-analyst` | read tools only: `fs_read`, `read_file`, `list_directory`, `grep`, `grep_search`, `glob`, `file_search`. No write or shell tool is mounted. |
| `adf-developer`, `-devops`, `-documentation`, `-project-manager`, `-qa` | the same plus `fs_write`, `str_replace`, `fs_append`, `execute_bash`, `control_bash_process`, `control_pwsh_process`. |
| `allowedTools` | not projected into a `permissions` block for any of the 8. Whether the five writer roles ask before writing or running a command therefore depends on the session's approval mode (Normal or Trust), not on the spec. In Trust mode they will not ask. |

The roles' tool lists are read-only in the spec for the three review roles, so the read-only boundary is expected to hold on KAS because the write tools are not mounted. That is the docs' and the projection's claim; no agent was started to confirm it.

### Controlled installation plan for your MacBook (NOT executed; needs your approval)
Choose the scope first.
- **Option A, project scope (recommended first):** install into one project's `.kiro/agents` so only that project sees `adf-*`. Command: `python3 scripts/adf.py install-kiro --dest <project>/.kiro/agents`.
- **Option B, global:** `~/.kiro/agents`.

Steps for either option:
1. Clean tree at `9ee9fc3` or later: `git status -sb`, `git rev-parse HEAD origin/feature/framework-v1`.
2. Mandatory backup, global option: `cp -Rp ~/.kiro/agents ~/.kiro/agents-backup-$(date +%Y%m%d-%H%M%S)`. Project option: copy the project's `.kiro/agents` if it exists.
3. `python3 scripts/adf.py check`, `python3 -m unittest discover -s tests`, and `python3 scripts/adf.py scan` (expect exit 0).
4. `python3 scripts/adf.py install-kiro --dest <DEST> --dry-run`. Read the output: every line should be `create`, `keep` or `update`. Stop on `conflict` or `blocked`.
5. `python3 scripts/adf.py install-kiro --dest <DEST>` (no `--force`). Keep the terminal open until it ends.
6. `python3 scripts/adf.py status --dest <DEST>` (8 `ok`) and `kirocrew agent validate <DEST>` (it also checks your other agents; judge only `adf-*` lines).
7. Runtime checks, in order, each by you in the dashboard: (a) Customize, Custom agents lists the 8 names; (b) open a chat tab, `/agent adf-reviewer`, ask it to create a file in a scratch folder: expected, it has no write tool; (c) `/agent adf-qa` in Normal approval mode, ask it to create a scratch file: expected, an approval prompt appears; (d) restart the gateway and run `status` again: the 8 files and `.adf-manifest` must be unchanged; (e) `kirocrew agent list`.
8. If anything looks wrong: `python3 scripts/adf.py rollback --dest <DEST> --dry-run`, then without `--dry-run`. Do not use `rm adf-*.json`. Worst case, restore the backup copy.
9. Rules during the pilot: no `--force` on files you edited, do not kill the install, no special permission bits on managed files, keep the backup until the pilot ends.

### Using the same framework with Codex
Per Kiro Crew docs (`steering-and-hooks.md`, `agent-spec-fields.md`), the Codex backend receives no agent spec and reads the project's `AGENTS.md` from its working directory. The portable layer is therefore `python3 scripts/adf.py install-codex --target <project>`, which writes the shared rules, the roles and the 8 full role prompts into `AGENTS.md` (or `--output AGENTS.adf.md`). Codex does not enforce the Kiro tool lists. To test: install Codex CLI yourself (not installed here; that is your decision and may involve an account), generate the file into a scratch project, start a Codex-backed session in that folder (`agent.acp_backend = codex`), and ask it to name the roles and quote one role prompt. Until you do, "Codex reads the generated file" is documentation, not verified.

## Unverified after this pilot
- Any live kiro-cli or KAS session loading an `adf-*` spec, and `/agent adf-<role>` working.
- Enforcement of `tools` and `allowedTools` at runtime, and the approval behaviour of the five writer roles.
- That the gateway leaves `adf-*` files and `.adf-manifest` alone across restarts.
- Codex reading the generated `AGENTS.md`.
- Project-scoped `.kiro/agents` pickup in this setup.
- Behaviour on other filesystems or other OS users; SIGKILL recovery (round-4 finding R4-02); the sticky-bit manifest lock-out (R4-01).
- Gitleaks coverage beyond its default rules.
- Reviewer independence: all four rounds are agent sessions of one model family. No human review, no authenticated identity.

Open Low findings R4-01 to R4-04 were not fixed (they did not block the scratch pilot).
