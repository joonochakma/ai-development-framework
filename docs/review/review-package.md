# Independent review package

Status: **review NOT performed.** This package is for a reviewer who is not the author. Author self-checks below are not review evidence.
Scope: branch `feature/framework-v1`, files `scripts/adf.py`, `agents/specs/*.json`, `adapters/`, `tests/`, `docs/`.
Reviewer reproduces: `python3 -m unittest discover tests`, `python3 scripts/adf.py check`, `kirocrew agent validate agents/specs`.

Reviewer records result per item as pass / fail / n/a with evidence, in `docs/review/review-record.md` (not yet created; reviewer creates it).

## 1. Security and permissions
- [ ] Each spec's `tools` vs role: reviewer, architect, product-analyst have no `fs_write`. They do have `execute_bash` (reviewer, architect). Decide if acceptable; bash can write files.
- [ ] `allowedTools` lists read tools only; confirm nothing else auto-approves.
- [ ] No secrets: the T6 check uses 4 marker strings only; run a real scanner.
- [ ] Script writes only under `--dest` / `--target`; check path handling (`..`, symlinks).
Known author concern: `execute_bash` on reviewer weakens "no edit" separation.

## 2. Installation safety and idempotency
- [ ] Repeat install gives identical results (T4 covers status after sync).
- [ ] Only `adf-*.json` touched (T4 checks `other.json` survives).
- [ ] `install-kiro` does not prune; `sync-kiro` prunes only `adf-*`.
Known gaps: no backup step in the script; `install-codex` overwrites `AGENTS.md`; no `--dry-run`; copies are not atomic.

## 3. Existing configuration preservation
- [ ] Run against a copy of `~/.kiro/agents` and diff.
- [ ] Confirm `kirocrew*.json` and `kirocrew.lock` are never written.
Known gap: a user-edited `adf-*.json` is overwritten without warning.

## 4. Agent role separation
- [ ] 8 specs match `agents/roles.md`; T2 counts bullets only, not names.
- [ ] Reviewer cannot self-approve: enforced by prompt text only, not by tooling.
- [ ] Author/reviewer separation across sessions is not enforced.

## 5. Cross-provider compatibility
- [ ] Kiro: specs pass `kirocrew agent validate`. Runtime loading by kiro-cli not tested.
- [ ] Codex: Kiro Crew docs say only `AGENTS.md` is read. Codex CLI not installed here; nothing tested on Codex.
- [ ] Ollama: not implemented.

## 6. Test coverage
- 6 tests, coverage not measured. No tests for: path traversal, install-codex overwrite, CLI error codes, malformed spec input beyond JSON parse, non-ASCII.
- Traceability: `docs/requirements-traceability.md`.

## 7. Compliance with approved policies
- [ ] Walk `docs/requirements-traceability.md` and challenge any "Partial".
- [ ] Confirm no merge, PR, deploy or spend occurred (`git log`, no PRs).
- [ ] Open item: D1–D20 numbering is unconfirmed.
