# Trust model and known limits

Supported use: one operator, one macOS or Linux machine, one OS user. Not supported: Windows, shared multi-user hosts, unattended production use.

## Installer (`scripts/adf.py`)
- Everything inside the destination is reached through a directory file descriptor opened with `O_NOFOLLOW`. A symlink at a spec, the manifest, `.adf-backup`, a stamp directory or a temp name is refused. The destination directory itself must not be a symlink. Parent directories of the destination are resolved normally, because macOS `/tmp` and `/var` are symlinks. Do not point `--dest` below a directory an untrusted user can write to.
- One exclusive `flock` on the destination directory serialises `install-kiro`, `sync-kiro`, `rollback` and `install-codex` (30 s wait, then exit 1). `flock` is advisory: it protects against other ADF processes, not against other programs editing the directory.
- Backups are stored with SHA-256 hashes in `.adf-manifest`. The manifest sits in the same directory as the files it describes. Anyone who can write there can rewrite both the backup and its hash. The hashes detect corruption and accidental edits, not a local attacker with write access.
- Rollback never overwrites files you edited after the install. `--force` saves your current copies under `.adf-backup/rb-<stamp>/` first.
- Between a plan and its apply, another program can still change a file. ADF's own locking does not cover that.

## Reservations (`scripts/adf_coord.py`)
- Local ownership verification: `reserve` prints a random token once and stores only its SHA-256. `renew` and `release` need the owner label and the token. `recover` works only on an expired reservation and issues a new token.
- This is not an authenticated identity. Any process running as the same OS user can read or edit `.adf-state`. The state directory is created mode 0700 and refused if it is a symlink, owned by someone else, or group/world-writable. That is the only protection against other OS users.
- Task ids are case-insensitive: on a case-insensitive filesystem (default macOS) `Alpha` and `alpha` are one file, so `reserve` rejects an id that differs only by case from an existing one, and creation never replaces an existing file (it uses a hard link, not a rename).
- Free text in `--source` is redacted with best-effort patterns; owner, branch, worktree and paths are stored as given.
- Multi-user or multi-machine identity needs an authenticated central store. That is not built (next-tasks item 8).
- The token appears on stdout once. Prefer the `ADF_RESERVATION_TOKEN` environment variable over `--token`, which is visible in the process list.

## Review evidence
- `validate-handover` accepts `reviewed`, `merged` or `deployed` only if the evidence names a record under `docs/review/review-record*.md` that has no symlinks, carries Reviewer, Session, Reviewed commit and Verdict, matches the evidence and the handover commit, does not say FAIL, and, when the repository is a git checkout, names a commit that exists in it (existence only; a branch or tag whose name looks like hex can satisfy it, a commit from another branch or an unreachable one counts, an abbreviated record hash prefix-matches the handover hash, and the check is skipped without error when `--root` is not a git checkout; it is not checked that the record file is committed or that the commit is on this branch).
- Structured evidence alone cannot prove that the reviewer was independent. The record is a text file the author's session could also write. The check proves format and consistency, not honesty. Independence still needs a human to confirm that the named session was started separately, with no shared context, and to look at its transcript.
- Round 1 and round 2 reviewers were agent sessions of the same model family as the author. The round-2 review was done by the dashboard chat that later wrote the remediation, so it cannot review that remediation.

## Secrets
- `adf_secrets.redact` is best-effort log and handover hygiene. It misses bare high-entropy strings, split or encoded values and unknown formats. It is not a scanner and must not be treated as one.
- Regressions found in round 4 (R4-03): after the round-3 tightening these are no longer redacted: `pwd` or `auth` labels with `=` or `:` and a value, and the spoken form ("token is ...", "access key is ...", "pwd is ...", or "password is" with a plain word as the value). Treat them as misses.
- Known misses after round 3: bare high-entropy strings (a 40-character AWS secret key without context, 64-hex, base64), `curl -u user:pass`, `mysql -pPASS`, quoted values containing spaces, values with look-alike or zero-width characters. Over-redaction is possible for ordinary words that follow a credential-like label and a colon.
- `python3 scripts/adf.py scan` runs Gitleaks if it is already on PATH, with `.gitleaks.toml`. It never installs anything. It prints the resolved path and the program's own `version` output, then scans git history and, separately, the working-tree files (`--no-git`), because any program named `gitleaks` on PATH would otherwise be trusted blindly. It was executed once with Gitleaks 8.30.1 (history 0 findings; working tree 0 after deleting generated `__pycache__` folders, whose compiled test strings otherwise match). The two passes use flags Gitleaks 8.30.1 accepted. `.gitleaks.toml` allowlists only the two test files that build synthetic credentials. If Gitleaks is missing it exits 3 and says the scan was not run. Run it with `PYTHONDONTWRITEBYTECODE=1` or after clearing `__pycache__`.

## Providers
- Not runtime-tested: kiro-cli loading of `adf-*` specs, tool permission enforcement (`tools`, `allowedTools`), and Codex reading `AGENTS.md`. Neither CLI is installed on the development machine. Statements in `adapters/` come from Kiro Crew documentation shipped with KiroCrew.app.
- Codex does not receive the Kiro tool lists. The generated `AGENTS.md` carries the full role prompts and says the allowlists are not enforced there.

## Delegation boundary (added 2026-12-01)
Kiro Crew adds `kirocrew-core` (spawn tools, memory) and `kirocrew-cron` to a user-level custom spec with a non-empty `tools` list unless `excludedTools` names `@<server>` or `@<server>/*` (`acp/default_crew_servers.py`, 0.13.1). `scripts/adf.py check` therefore requires every role except `adf-project-manager` to exclude both, allows only `adf-project-manager` three per-tool spawn grants (`spawn_run`, `spawn_sub_agents`, `spawn_status`), requires it to exclude `@kirocrew-cron`, and rejects wildcard grants, hand-declared kirocrew servers and spawn tools in `allowedTools`. `install-kiro`, `sync-kiro` and `check` all refuse a spec that breaks this.
Evidence: an offline run of Crew's own helper (`docs/pilot/verify_default_servers.py`; before: `verify_default_servers.before.txt`, after: `.after.txt`) shows what Crew adds. It does not show what KAS enforces at runtime; that is untested. Limits: the project manager still has `execute_bash`, so the check says nothing about what a shell can run; a session granted orchestrator memory gets Crew's `memory` tool appended by Crew regardless of `tools` (docs `agent-spec-fields.md`); the check reads declared fields only.
