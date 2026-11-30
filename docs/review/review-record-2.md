# Review record 2

- Reviewer: kirocrew-dashboard-review
- Session: unavailable-not-exposed
- Reviewed commit: b2f979ccd13732258daca0ce67417b508e6d8346
- Verdict: PASS WITH CONDITIONS
- Scope: independent security review of `feature/framework-v1` at `b2f979c`, which includes the round-1 fix commit `6df4b34`.
- Reviewer details: the reviewer was the Kiro Crew dashboard chat (agent `kirocrew`) acting in a review role. The platform did not expose a session identifier to the agent, hence `unavailable-not-exposed`. This reviewer did not write `6df4b34`/`b2f979c`, but it is the same chat session that later wrote the remediation below. It must NOT be counted as the reviewer of the remediation (round 3 needs a fresh session).
- Evidence limits: the author-side session cannot prove its own independence. See `docs/trust-model.md`. The full report was sanitised (home-directory and scratch paths removed) before being committed.

## Method
Cloned the branch read-only into a scratch directory, reran the test suite (61 tests, all passed), and reproduced the round-1 vulnerabilities on `ed12b06` and retried them on `b2f979c`. Ran adversarial experiments in temp directories only: parallel installers, planted symlinks, tampered manifests and backups, malformed reservation files, forged review evidence, redaction probes. Nothing was installed under `~/.kiro/agents`.

## Round-1 findings F1-F19
F1 and F2 were reproduced on `ed12b06` and confirmed fixed on `b2f979c`. F3, F4, F6, F7 and F15 were tested on `b2f979c`: fixed, with the gaps listed below. F5, F8-F14 and F16-F19 were checked by reading the code and tests, with no separate experiment.

## Findings (round 2)
| ID | Severity | Finding | Evidence |
|---|---|---|---|
| N1 | Medium | Concurrent installers corrupt state. | 12 parallel `install-kiro` runs on a new destination: 6 failed and `.adf-manifest` ended as invalid JSON. Rollback then refused. No lock; all writers shared one temp-file name. |
| N2 | Medium | Predictable temp file followed symlinks (installer and reservation store). | A symlink planted at `.adf-architect.json.adf-tmp` made install overwrite the link target. Same for `reservations/.T8.tmp`. |
| N3 | Medium | A symlinked `.adf-backup` sent backups outside the destination. | Forced install copied the user's file into the link target. |
| N4 | Medium | Rollback was not edit-safe for restored files, did not hash backups, and followed a symlinked `--dest`. | Post-install edit lost with exit 0. Altered backup restored. Files removed through a symlinked destination. |
| N5 | Medium | Reservation ownership unauthenticated. | `release --owner alice` by any caller succeeded; any name could recover an expired reservation. |
| N6 | Medium | One malformed reservation file crashed the store. | `{}` caused KeyError on that task. A string `expires` made every `reserve` raise TypeError. |
| N7 | Medium | Review evidence forgeable. | `record=/etc/hosts` and `../` paths passed. Any existing file passed. The record's content was never read. Reviewer-differs check was a string compare. |
| N8 | Medium | Secret redaction weak. | 14 of 18 synthetic probes leaked: bare AWS secret key, temporary AWS key IDs, `gho_`/`ghs_` tokens, Slack `xoxs-`, Stripe live keys, Google API keys, JWTs, credentials inside URLs, JSON-quoted passwords. No scanner had run. |
| N9 | Low | `install-codex` crashed when `AGENTS.md` was a directory. Generated file listed role descriptions only, not the role prompts. | Traceback; 24-line output. |
| N10 | Low | Five roles hold `execute_bash` and `fs_write` in `tools` (with `allowedTools` read-only). Behaviour untested at runtime. `check()` crashed on non-string tool entries. | Code review. |

Other round-2 observations: traceability row D46 said "edit-safe" before N4 was fixed, and D9/D49/D50 treated structured evidence as proof of review.

## Verdict at the time
PASS WITH CONDITIONS for a controlled, single-operator install into a scratch or backed-up directory. Conditions: one installer at a time, dry run first, back up `~/.kiro/agents`, do not use `rollback --force`, treat reservations and "reviewed" status as claims, run a real scanner, fix N1, N2, N3, N6 and N7 before shared use, then run a round-3 review in a new session.

## Remediation (author session, after this review)
Implemented in the commit that adds this file. Each row has regression tests; "Not independently verified" until round 3.

| ID | Remediation | Tests |
|---|---|---|
| N1 | Per-destination exclusive `flock` on the directory (30 s timeout, clean exit 1); unique `O_EXCL` temp names. Rollback and `install-codex` lock too. | `tests/test_adf_round2.py` Concurrency |
| N2 | All installer I/O goes through a directory file descriptor with `O_NOFOLLOW`; temp names are random, created `O_EXCL`. State store uses `mkstemp`, `O_NOFOLLOW` reads, lock and log opened without following links. | Adversarial `test_n2_*`; `tests/test_coord.py` OwnershipAndSchema |
| N3 | `.adf-backup`, stamp directories and `.adf-manifest` must be real directories/files; anything else is refused (exit 2 or 1). | Adversarial `test_n3_*` |
| N4 | Manifest records SHA-256 of every backup, of what install wrote, and previous installed hashes. Rollback verifies backup hashes, refuses (exit 2) if any affected file was edited after install, saves edited files to `.adf-backup/rb-<stamp>/` under `--force`, refuses symlinks and non-regular files, and undoes itself on failure. | Adversarial `test_n4_*` |
| N5 | Reservation token (random, only its SHA-256 stored, never listed). `renew`/`release` need owner label and token. `recover` works only on expired reservations and rotates the token. State directory must be private (0700, owned by the user). Documented as local verification only. | OwnershipAndSchema `test_n5_*`, Cli |
| N6 | Schema validation of every reservation file; invalid or non-regular files are treated as corrupt and expired (recoverable). | OwnershipAndSchema `test_n6_*` |
| N7 | Records must be `docs/review/review-record[-name].md`, no symlinks or traversal, must carry Reviewer, Session, Reviewed commit and Verdict, which must match the handover evidence and commit. FAIL verdicts are rejected. A caveat is printed that this cannot prove independence. | `tests/test_coord.py` ReviewIntegrity |
| N8 | Shared pattern module `scripts/adf_secrets.py` widened and tested on synthetic credentials. `adf.py scan` runs Gitleaks only if already installed and reports "not run" (exit 3) otherwise. `.gitleaks.toml` added. Redaction is documented as not a substitute for scanning. Gitleaks was NOT executed here (not installed). | `tests/test_coord.py` Redaction; Scan |
| N9 | Directory, FIFO, symlink and non-regular `AGENTS.md` are refused (exit 2). Generated file contains every full role prompt and states that Codex does not enforce the Kiro tool lists. | Codex tests |
| N10 | `check()` validates tool entries are strings. Permissions and provider behaviour stay documented as not runtime-tested. | Scan `test_check_survives_malformed_specs` |

## Status
Round 3 is required on the remediation commit, in a fresh separate session. Nothing in this repository is independently verified at the remediation commit until that record exists.
