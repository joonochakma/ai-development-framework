# Local install and rollback (macOS)

Status: tested only against temporary directories (`tests/test_adf.py`, `tests/test_adf_round2.py`); reviewed through round 4 by same-model-family agent sessions (READY WITH CONDITIONS, `docs/review/review-record-4.md`); this is not human review and not authenticated independent review. Global install into `~/.kiro/agents` has NOT been done and needs owner approval.
The installer touches only `adf-*.json`, `.adf-manifest` and `.adf-backup/` inside the destination.
Exit codes: 0 ok, 1 problem or drift, 2 conflict (nothing written).

## Before you start
```
cd /Users/joonopohrchakma/.kiro/crew/workspace/ai-development-framework
git status -sb
python3 -m unittest discover tests
python3 scripts/adf.py check
kirocrew agent validate agents/specs
```

## Dry run
```
python3 scripts/adf.py install-kiro --dest "$KIROCREW_SCRATCH/agents-test" --dry-run
python3 scripts/adf.py install-kiro --dest "$KIROCREW_SCRATCH/agents-test"
python3 scripts/adf.py install-kiro --dest "$KIROCREW_SCRATCH/agents-test"   # second run changes nothing
python3 scripts/adf.py status --dest "$KIROCREW_SCRATCH/agents-test"
```

## Install into ~/.kiro/agents (after approval)
1. Dry run: `python3 scripts/adf.py install-kiro --dry-run`
2. MANDATORY full backup before any install into `~/.kiro/agents`: `cp -Rp ~/.kiro/agents ~/.kiro/agents-backup-$(date +%Y%m%d)`. Always pass an explicit `--dest` for the first pilot runs (a scratch directory first).
3. Install: `python3 scripts/adf.py install-kiro`
4. Check: `python3 scripts/adf.py status` and `kirocrew agent validate`

If the installer reports a conflict (an `adf-*.json` you edited or that it did not install), nothing is written. Review the file, then either rename it or re-run with `--force`. `--force` backs up the old file first.
`sync-kiro` also removes `adf-*` files it installed earlier that are no longer in the repo. It never removes files it did not install.

## Rollback
```
python3 scripts/adf.py rollback --dry-run
python3 scripts/adf.py rollback
```
This undoes the last install or sync: it removes files that install created and restores backed-up files from `~/.kiro/agents/.adf-backup/<stamp>/` after checking their hashes. It stops with exit 2 if you edited an affected file since the install (nothing is changed). Run it again to undo the one before. Do not use `--force` unless you accept that your edited copies are moved to `.adf-backup/rb-<stamp>/`.
Manual fallback: restore from the backup copy you made in step 2. Do not use `rm ~/.kiro/agents/adf-*.json`: it also deletes any `adf-*` agents of your own and restores nothing.

## Codex
```
python3 scripts/adf.py install-codex --target <project> --dry-run
python3 scripts/adf.py install-codex --target <project>
```
The generated file carries the shared rules, the roles and every full role prompt. It lists the Kiro tool allowlists for information only: Codex does not enforce them. If `<project>/AGENTS.md` is a directory, symlink or other non-regular file, the command refuses (exit 2). If it exists and ADF did not generate it, the command refuses (exit 2). Use `--output AGENTS.adf.md` to write beside it, or `--force` (backs up to `AGENTS.md.bak-<stamp>`). Rollback: delete the generated file or restore the backup.
Whether Codex reads `AGENTS.md` is documented by Kiro Crew but untested here: the Codex CLI is not installed.

## Safety behaviour (tested in temp directories only)
- Symlinks, FIFOs and directories at any managed name (specs, `.adf-manifest`, `.adf-backup`, backup stamp directories) are refused, never followed. The destination itself must not be a symlink.
- One installer at a time per destination: a lock on the directory makes parallel runs wait (30 s) and then exit 1.
- Each backup is stored with its SHA-256 in `.adf-manifest`. Rollback refuses (exit 1) if a backup does not match, even with `--force`.
- Rollback refuses (exit 2) if you edited an affected file after the install. `--force` first saves your current copy in `.adf-backup/rb-<stamp>/`.
- An invalid destination (a file, unwritable path) gives a one-line error, not a traceback.
- A managed file larger than 4 MiB is refused (exit 2), never truncated into a backup. File permission bits are kept across install and rollback.
- If an install fails or is interrupted (Ctrl-C), it undoes what it did. If the undo itself fails (for example the disk is full), it prints `UNDO INCOMPLETE` with the backup folder; restore your originals from there by hand.
- Details and limits: `docs/trust-model.md`.

## Secret scan
`python3 scripts/adf.py scan` runs Gitleaks if it is already installed. It never installs it. Exit 0 clean, 1 findings or error, 3 Gitleaks not found (scan not run). Run it before you push, with `PYTHONDONTWRITEBYTECODE=1` or after deleting `__pycache__` folders (compiled test strings match). It was run once with Gitleaks 8.30.1 and found nothing (`docs/pilot/scratch-pilot-2026-11-30.md`).

## Pilot conditions and open Low findings (round 4)
- Do not close the terminal or kill the process during an install. Only Ctrl-C is undone automatically. After SIGTERM, SIGHUP, SIGKILL or power loss a forced install can leave an edited file overwritten with no manifest entry; the original is in the newest `.adf-backup/<stamp>/` folder. Compare it with the file, restore by hand, then re-run (R4-02).
- Do not set the sticky bit or other special mode bits on managed files. A sticky-bit file makes a forced install write a manifest the loader then rejects; recover by moving `.adf-manifest` aside as described below (R4-01).
- Avoid `--force` on files you edited unless the step-2 backup exists.

## Known limits
- Whether kiro-cli loads `adf-*` specs, and whether `tools` / `allowedTools` are enforced, is untested at runtime.
- The manifest and the hashes sit next to the files they protect. They catch accidents and corruption, not a local attacker with write access to the destination.
- Parent directories of `--dest` are not checked for symlinks (macOS `/tmp` and `/var` are symlinks).
- macOS and Linux only (`flock`, `dir_fd`). Not supported on Windows.
- Deleting `.adf-manifest` makes every edited `adf-*` file a conflict, and rollback history is lost.
- Manifests written by earlier versions of `adf.py` (before the hashed-backup format) are rejected with `invalid manifest`. Only test destinations have them. To recover, move `.adf-manifest` and `.adf-backup/` aside (do not delete the backups until you have checked them), then install again; existing identical files report `keep`, edited ones report a conflict.
- Leftover `.<name>.<pid>.<random>.adf-tmp` files after a crash are not cleaned up automatically; delete them by hand.
