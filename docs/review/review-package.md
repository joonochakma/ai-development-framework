# Independent review package

Status: round 1 (`ed12b06`, FAIL), round 2 (`b2f979c`, PASS WITH CONDITIONS) and round 3 (`475c54a`, PASS WITH CONDITIONS, `docs/review/review-record-3.md`) are done. The commit that remediates round 3 has NOT been independently reviewed. Round 4 must be written to `docs/review/review-record-4.md` by a fresh session (not the author, not the round-2 chat; the round-3 subagent has seen this code, so prefer a new one).
Reproduce: `python3 -m unittest discover -s tests` (127 tests), `python3 scripts/adf.py check`, `kirocrew agent validate agents/specs`, and `python3 scripts/adf.py scan` if Gitleaks is installed (it was not on the development machine).
Scope: `scripts/adf.py`, `scripts/adf_coord.py`, `scripts/adf_secrets.py`, `agents/specs/*.json`, `adapters/`, `tests/`, `docs/` (especially `docs/trust-model.md`).

Rules for the reviewer: do not be the session that wrote or remediated the code (the round-2 reviewer and the remediation author share one dashboard chat). Do not trust earlier test results; rerun them. Do not modify implementation files, install agents globally, open PRs or touch WBM repositories. Start the record with the four header lines `- Reviewer:`, `- Session:`, `- Reviewed commit:`, `- Verdict:` (the handover validator reads them).

Checklist:
1. Verify the remediation tables in `review-record-2.md` (N1-N10) and the disposition of R3-01..R3-12 (see commit message and `docs/trust-model.md`) with your own experiments, and try to bypass each fix: parallel installers, planted symlinks at every managed name, hash and manifest tampering, rollback after edits, reservation tokens and the state directory, forged review records, redaction probes.
2. Look for new problems introduced by the fixes: `dir_fd` handling, lock behaviour on other filesystems, undo paths, `rb-*` directories, manifest migration (old manifests lack the new fields and are now rejected).
3. Existing configuration preservation: foreign `adf-*` files, `kirocrew*.json`, non-ADF `AGENTS.md`.
4. Permissions: read-only role allowlist; five roles hold write and shell tools; runtime enforcement is untested.
5. Provider claims: only what Kiro Crew docs say; nothing runtime-tested on kiro-cli or Codex.
6. Traceability: challenge every status in `docs/requirements-traceability.md`, especially D9, D20, D24, D37, D46, D49, D50.
7. Run Gitleaks if you have it, and report the result. Do not install software on the owner's behalf.
Known open items are listed in `docs/review/review-record-2.md` and `docs/trust-model.md`.
