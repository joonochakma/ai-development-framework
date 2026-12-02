# Review record 1

- Reviewer: kirocrew-research
- Session: 6d8ce479cfdc3023
- Reviewed commit: ed12b061b98728f87eb2831dd4e91b15e0ce78f8
- Verdict: FAIL
- Notes: the reviewer was a subagent (agent kirocrew-research) started with no memory, lessons or project context, and told to be adversarial. It did not write the code. It was briefed by the author's session, using the author's review package. It is the same model family as the author, so this is a separate-session review, not a human one. The product owner ruled that a separate agent session qualifies. Observed: 40 tests OK, `adf.py check` ok, `kirocrew agent validate` 0 problems.
- Evidence limits: the transcript path below is local to one machine and is not in the repository. The header fields above are asserted by the author's session and cannot prove independence (see `docs/trust-model.md`).
- Full transcript: `/Users/joonopohrchakma/.kiro/crew/subagents/6d8ce479cfdc3023/result.txt` (local to this machine).
- Result: 3 blocking, 12 major, 4 minor findings. Every blocking and major finding was reproduced by the reviewer with commands.

## Findings and disposition
Fixed in the commit after `ed12b06`, each with a regression test (`tests/test_adf.py` Hardening, `tests/test_coord.py` ReservationHardening, Handover, Resume).

| ID | Sev | Finding | Disposition |
|---|---|---|---|
| F1 | blocking | Tampered manifest let rollback delete or write outside `--dest` | Fixed: manifest names/stamps validated by regex, corrupt manifest is a clean error. Test `test_f1_*` |
| F2 | blocking | Installer followed symlinks (file and `--dest`) | Fixed: symlinks never touched, even with `--force`; atomic write via `os.replace`. `test_f2_*` |
| F3 | blocking | Validator accepted "LGTM", "N.A.", "reviewed by me" as independent review | Fixed: evidence must be `reviewer=<id> session=<id> record=<path>`, reviewer differs from owner, record file must exist, duplicate fields rejected. `test_reviewed_needs_structured_*` |
| F4 | major | `sync --force` crashed on foreign `adf-*.json` | Fixed: foreign files are reported, never pruned. `test_f4_*` |
| F5 | major | Install and rollback not transactional | Fixed: undo on failure, rollback pre-flight, atomic manifest. `test_f5_*` |
| F6 | major | Rollback deleted user-edited files | Fixed: refuses (exit 2) unless `--force`. `test_f6_*` |
| F7 | major | `install-codex` followed symlinks; same-second backups clobbered | Fixed: symlinks refused, unique backup names. `test_f7_*` |
| F8 | major | Permission check was a denylist | Fixed: read-only roles must use only `fs_read`, `grep`, `glob` (checked in `tools` and `allowedTools`). `test_f8_*` |
| F9 | major | `recover` ignored branch/worktree conflicts | Fixed: shared conflict helper. `test_f9_*` |
| F10 | major | Paths not normalised | Fixed: `normpath`; empty, absolute and `..` rejected. `test_f10_*` |
| F11 | major | resume-check passed with no parseable branch or detached HEAD | Fixed. `test_f11_*` |
| F12 | major | `implemented` accepted "none" as results | Fixed. `test_status_word_boundary_and_weak_results` |
| F13 | major | Traceability overclaimed | Fixed: D9, D20, D21, D24, D32, D49, D50 downgraded or reworded. |
| F14 | major | Adapter docs said "Verified" and cited docs the reviewer could not find | Fixed: wording now "per Kiro Crew docs shipped with KiroCrew.app, not runtime-tested", with the doc paths. The docs are at `/Applications/KiroCrew.app/.../kiro_crew/docs/`, which the reviewer did not search. |
| F15 | major | Redaction missed AWS secret keys, `sk-`, `glpat-`, `github_pat_` | Fixed in `redact`. A real scanner (gitleaks) is still not run: open. |
| F16 | minor | Non-dict reservation file; ttl <= 0; owners unauthenticated | Fixed for the first two. Owner names are a trust convention: documented as a known limit. |
| F17 | minor | `--run` had no timeout; ancestor check hid foreign commits | Fixed: 600 s timeout, output tail, "N commits since handover". `shell=True` kept: command comes from the operator. |
| F18 | minor | Status prefix match; stale docstring and review package | Fixed. |
| F19 | minor | No fsync; log read could hit a partial line | Fixed. |

## Not fixed / open
- `fcntl` means `adf_coord.py` does not run on Windows.
- Owner names in reservations are not authenticated.
- Concurrent installers are not locked.
- No real secret scanner has been run.
- Runtime behaviour in kiro-cli and Codex is untested (neither is installed here).

## Re-review
The fixes were written by the author and have NOT been reviewed. A second separate-session review of the fix commit is needed before any requirement is called reviewed.

## Later rounds
Round 2 (commit `b2f979c`) is in `docs/review/review-record-2.md`. Its findings N1-N10 were remediated afterwards; the remediation awaits round 3 (a fresh session).
