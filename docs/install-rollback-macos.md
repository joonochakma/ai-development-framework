# Local install and rollback (macOS)

Nothing here has been run for real. Do not run it until the owner approves global installation.
Specs are installed to `~/.kiro/agents/adf-*.json`. The script touches only files named `adf-*.json`.

## Before you start
```
cd /Users/joonopohrchakma/.kiro/crew/workspace/ai-development-framework
git status -sb
python3 -m unittest discover tests
python3 scripts/adf.py check
kirocrew agent validate agents/specs
```

## Dry run into a scratch folder (safe)
```
python3 scripts/adf.py install-kiro --dest "$KIROCREW_SCRATCH/agents-test"
python3 scripts/adf.py status --dest "$KIROCREW_SCRATCH/agents-test"
```
Expect 8 `ok` lines. Running install twice must give the same result (idempotent).

## Install (after approval)
1. Back up: `mkdir -p ~/.kiro/agents-backup && cp -p ~/.kiro/agents/*.json ~/.kiro/agents-backup/`
2. Install: `python3 scripts/adf.py sync-kiro`
3. Check: `python3 scripts/adf.py status` then `kirocrew agent validate`
4. Confirm your other agents (`kirocrew*.json`) are unchanged: `diff -r` against the backup, expecting only new `adf-*` files.

## Rollback
Remove only the framework agents:
```
rm ~/.kiro/agents/adf-*.json
```
Then confirm: `diff -r ~/.kiro/agents ~/.kiro/agents-backup` shows no differences.
If a non-`adf` file changed, restore it from `~/.kiro/agents-backup/`.

## Codex
`python3 scripts/adf.py install-codex --target <project>` overwrites `<project>/AGENTS.md`. Back it up first (`cp <project>/AGENTS.md <project>/AGENTS.md.bak`). Rollback: restore the backup, or `git checkout -- AGENTS.md` in that project.

## Known limits
- `install-codex` overwrites without asking. Listed in the review package as a finding to fix.
- Kiro Crew rebuilds only `kirocrew.json` at start; whether it reads `adf-*` specs automatically is unverified.
