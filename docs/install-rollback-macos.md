# Local install and rollback (macOS)

Status: tested only against temporary directories (`tests/test_adf.py`). Global install into `~/.kiro/agents` has NOT been done and needs owner approval.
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
2. Optional full backup: `cp -Rp ~/.kiro/agents ~/.kiro/agents-backup-$(date +%Y%m%d)`
3. Install: `python3 scripts/adf.py install-kiro`
4. Check: `python3 scripts/adf.py status` and `kirocrew agent validate`

If the installer reports a conflict (an `adf-*.json` you edited or that it did not install), nothing is written. Review the file, then either rename it or re-run with `--force`. `--force` backs up the old file first.
`sync-kiro` also removes `adf-*` files it installed earlier that are no longer in the repo. It never removes files it did not install.

## Rollback
```
python3 scripts/adf.py rollback --dry-run
python3 scripts/adf.py rollback
```
This undoes the last install or sync: it removes files that install created and restores backed-up files from `~/.kiro/agents/.adf-backup/<stamp>/`. Run it again to undo the one before.
Manual fallback: `rm ~/.kiro/agents/adf-*.json ~/.kiro/agents/.adf-manifest`. Other agents (`kirocrew*.json`) are never touched.

## Codex
```
python3 scripts/adf.py install-codex --target <project> --dry-run
python3 scripts/adf.py install-codex --target <project>
```
If `<project>/AGENTS.md` exists and ADF did not generate it, the command refuses (exit 2). Use `--output AGENTS.adf.md` to write beside it, or `--force` (backs up to `AGENTS.md.bak-<stamp>`). Rollback: delete the generated file or restore the backup.
Whether Codex reads `AGENTS.md` is documented by Kiro Crew but untested here: the Codex CLI is not installed.

## Known limits
- Whether kiro-cli loads `adf-*` specs at runtime is untested.
- The manifest is trusted. Deleting `.adf-manifest` makes every existing `adf-*` file a conflict.
- Two installers running at once are not locked.
