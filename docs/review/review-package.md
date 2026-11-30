# Independent review package

Status: review round 1 done (separate agent session, commit `ed12b06`). See `docs/review/review-record.md`. The fixes are not yet reviewed: round 2 is pending.
Reproduce: `python3 -m unittest discover tests` (61 tests), `python3 scripts/adf.py check`, `kirocrew agent validate agents/specs`.
Scope: `scripts/adf.py`, `scripts/adf_coord.py`, `agents/specs/*.json`, `adapters/`, `tests/`, `docs/`.

Checklist for the next reviewer (record results in `docs/review/review-record-2.md`; the reviewer must not be the author session):
1. Security and permissions: read-only roles hold only `fs_read`, `grep`, `glob`; path and symlink handling; `shell=True` only for the operator-supplied `--run`.
2. Installation safety and idempotency: dry-run, conflicts (exit 2), transactional install, multi-step rollback, manifest validation.
3. Existing configuration preservation: foreign files, `kirocrew*.json`, non-ADF `AGENTS.md`.
4. Agent role separation: enforced by tool lists; reviewer independence is a recorded convention (`reviewer=`, `session=`, `record=`), not a technical guarantee.
5. Cross-provider compatibility: claims limited to Kiro Crew docs; nothing runtime-tested on kiro-cli or Codex.
6. Test coverage: 61 tests, no coverage measurement. Ask for tests of any gap you find.
7. Policy compliance: challenge each status in `docs/requirements-traceability.md`.
Known open items are listed at the end of the review record.
