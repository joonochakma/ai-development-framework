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
- Multi-user or multi-machine identity needs an authenticated central store. That is not built (next-tasks item 8).
- The token appears on stdout once. Prefer the `ADF_RESERVATION_TOKEN` environment variable over `--token`, which is visible in the process list.

## Review evidence
- `validate-handover` accepts `reviewed`, `merged` or `deployed` only if the evidence names a record under `docs/review/review-record*.md` that has no symlinks, carries Reviewer, Session, Reviewed commit and Verdict, matches the evidence and the handover commit, and does not say FAIL.
- Structured evidence alone cannot prove that the reviewer was independent. The record is a text file the author's session could also write. The check proves format and consistency, not honesty. Independence still needs a human to confirm that the named session was started separately, with no shared context, and to look at its transcript.
- Round 1 and round 2 reviewers were agent sessions of the same model family as the author. The round-2 review was done by the dashboard chat that later wrote the remediation, so it cannot review that remediation.

## Secrets
- `adf_secrets.redact` is best-effort log and handover hygiene. It misses bare high-entropy strings, split or encoded values and unknown formats. It is not a scanner and must not be treated as one.
- `python3 scripts/adf.py scan` runs Gitleaks if it is already on PATH, with `.gitleaks.toml`. It never installs anything. If Gitleaks is missing it exits 3 and says the scan was not run. As of the remediation commit the scan has not been executed on this machine.

## Providers
- Not runtime-tested: kiro-cli loading of `adf-*` specs, tool permission enforcement (`tools`, `allowedTools`), and Codex reading `AGENTS.md`. Neither CLI is installed on the development machine. Statements in `adapters/` come from Kiro Crew documentation shipped with KiroCrew.app.
- Codex does not receive the Kiro tool lists. The generated `AGENTS.md` carries the full role prompts and says the allowlists are not enforced there.
