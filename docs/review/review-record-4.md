- Reviewer: kirocrew-research-round4
- Session: c231ee549f036a08
- Reviewed commit: b38f7e4
- Verdict: READY WITH CONDITIONS

# Round 4 adversarial review of `feature/framework-v1` at b38f7e4 (remediation commit b57985d)

## 1. Limits of this review (read first)
- I am an agent session of a similar model family to the author and to the round 1 to 3 reviewers. I have no proof of independence and no human reviewed this. I do not know my own session id, so the header says `PENDING-ID`; the operator must fill it in from the platform.
- Platform: macOS, APFS (case-insensitive), Python 3.15.2. `gitleaks`, `kiro-cli` and `codex` are not installed here (`which` found none), so Gitleaks execution, kiro-cli loading, `allowedTools` enforcement and Codex reading `AGENTS.md` were NOT executed by anyone, including me. I did not run `kirocrew agent validate` (the round-3 reviewer says it writes to the Kiro data home) and did not touch `~/.kiro/agents` (I only listed its directory header once).
- The checkout was not modified: `git status --short` printed nothing before and after, and no `__pycache__` was created (`PYTHONDONTWRITEBYTECODE=1`). All experiments ran on copies under `/Users/joonopohrchakma/.kiro/crew/scratch/f226403b/r4-exp/` (`new/` = copy of b38f7e4 without `.git`, `old/` = `git archive 475c54a`). Only synthetic data was used.
- Experiments are samples, not proofs. Not covered: other filesystems, flock on network volumes, other OS users, root, a determined attacker with write access to the destination (outside the stated trust model), and real SIGKILL timing windows other than the one I injected (after the 3rd of 8 writes).
- Time-boxed: I did not write a new full suite; scripts are in `r4-exp/` (`a1.sh`, `a2.sh`, `a3.sh`, `b1.py` to `b4.py`, `c1.py`, `d1.py` to `d3.py`, `e1.py`, `f1.py`, `g1.py`, `h1.py`, `i1.py`, `j1.py`, `k1.py`, `m1.py`).

## 2. Real test and check output
- `python3 -m unittest discover -s tests` in the checkout: `Ran 127 tests in 7.593s`, `OK`. Same on the copy: `Ran 127 tests in 7.439s`, `OK`. `-v` run: 127 lines ending in `ok`. `tests/test_round3.py` alone: 21 tests, all pass.
- `python3 scripts/adf.py check`: prints `ok`, exit 0.
- Handover claim "the 16 new round-3 tests fail on the old code": confirmed. I copied `tests/test_round3.py` into the 475c54a tree: `Ran 21 tests`, `FAILED (failures=12, errors=4)` = 16 failing.
- `python3 scripts/adf.py scan`: `gitleaks not found: secret scan NOT run. Nothing was installed.`, exit 3.
- `python3 scripts/adf_coord.py validate-handover docs/handovers/2026-11-30-framework-v1.md`: `ok`. `git diff --stat b57985d b38f7e4` shows only the handover file changed, as the handover says.

### Mutation check of `tests/test_round3.py` (19 mutants on a copy, each run against `tests.test_round3` and the full suite)
Caught by a round-3 test: M1 case-alias check removed; M2 create-only write replaced by `os.replace`; M3b `_all` stops catching RecursionError/OverflowError; M4 undo catches only `Exception`; M5 undo failure always reported as "undone"; M6 4 MiB cap off; M7 file mode not applied; M8 manifest RecursionError not caught; M9 spec name type check dropped; M11 `--no-git` pass removed (2 tests); M12 git existence check off; M13 reservation `source` not redacted; M14 gitleaks allowlist widened back to `tests/.*`; M17 undo of created files removed (2 tests); M18 backup mode not stored.
Survived the round-3 tests:
- M3 (`_num` without OverflowError handling): redundant, `_all` also catches it. Equivalent behaviour, not a hole.
- M10 (re-add the `auth` keyword to the name=value rule) and M10b (broaden the "X is Y" rule to `token`): not pinned. The prose tests happen to pass either way (see R4-03).
- M15 (`Dest.subdir` kind check removed): behaviour unchanged, because `O_DIRECTORY|O_NOFOLLOW` also refuses. So the R3-15 "first layer pinned" test does not actually distinguish the mutant.
- M16 (reservation token check removed): survives `test_round3`, caught by the full suite (3 failures in `test_coord.py`).
So 15 of 19 are caught by their own round-3 test, 1 more by the older suite, 3 survive (M3 equivalent, M10, M10b) plus M15.

## 3. Findings
No Critical, High or Medium finding. Counts: Low 5, Info 6.

| ID | Severity | Finding | Reproduction | Evidence | Recommendation |
|---|---|---|---|---|---|
| R4-01 | Low | New file-mode preservation can write a manifest that the loader then rejects. If the original file has the sticky bit (mode above 0o777 after `S_IMODE`), `install --force` records it in `backup_modes`; `_load_manifest` requires 0..0o777. Install returns 0, then every later `install-kiro`, `sync-kiro` and `rollback`, with or without `--force`, refuses. A self-inflicted lock-out; no data is lost (original is in `.adf-backup/<stamp>/`). On this macOS setuid/setgid bits are dropped by the write, so only the sticky bit (and 0o1xxx) reproduced. | `echo MINE > adf-developer.json; chmod 1644 adf-developer.json; adf.py install-kiro --dest D --force; adf.py rollback --dest D --force` (`r4-exp/a2.sh`). Also mode 7777. | Install exit 0; manifest has `"backup_modes": {"adf-developer.json": 932}`; then `invalid manifest (bad backup_modes); refusing to continue`, exit 1 for install and rollback. Same scenario on 475c54a: rollback works (modes were not recorded). | Store `stat.S_IMODE(mode) & 0o777` (or accept `<= 0o7777`). Add a test with the sticky bit. |
| R4-02 | Low | R3-04 is fixed for Ctrl-C only. A SIGTERM, SIGHUP (terminal closed), SIGKILL or crash during `install --force` leaves a half-applied install: user files already overwritten, no manifest entry, so `rollback` says there is nothing to undo or later undoes only the second run. The user's original survives only in an orphaned `.adf-backup/<stamp>/` that nothing mentions; a re-run prints `keep` for the already-replaced file. The guide documents only Ctrl-C. | `r4-exp/slow.py` + `a3.sh`: pre-existing edited `adf-architect.json`, install `--force` paused at the 4th write, then signalled. | TERM (exit 143), HUP (129), KILL (137): 3 spec files written, `adf-architect.json` now holds the spec text, no `.adf-manifest`; re-run `install-kiro` prints `keep` for those, `rollback` removes only the later-created files and never restores "MINE"; the original stays in `.adf-backup/20261130T2035…/adf-architect.json`. | Install a SIGTERM/SIGHUP handler that raises, so the existing undo runs. Write the manifest entry (or a journal) before touching files, and report orphaned stamp directories in `status`. Document SIGKILL/power loss. Until then, make the pre-install copy of the agents directory mandatory. |
| R4-03 | Low | The R3-08 over-redaction fix removed true positives, and `docs/trust-model.md` does not list them as known misses. Previously redacted, now not: a `pwd` label with `=` or `:` and a value; an `auth` label with `=` or `:` and a value; "token is VALUE"; "access key is VALUE"; "pwd is VALUE"; "password is swordfish" (a plain word value without digit or symbol). Gained: Basic header, Azure `AccountKey=`, SendGrid, Twilio, Slack webhook. | `r4-exp/g1.py` compares `old/scripts/adf_secrets.py` with the new one over 45 synthetic samples. | 8 regressions (output of `g1.py`: `pwd=`, `auth=`, `auth:`, `is form token/auth/accesskey/pwd/plain word`), 5 new coverages. After redaction the leading word stays in output for "the password is X" ("the [REDACTED]"), fine. | Document the regressions in the trust model, or re-add `pwd`/`auth` with `=`/`:` only (not the "is" form). Keep the doc line "not a scanner". |
| R4-04 | Low | The reviewed-commit check proves less than the wording suggests. (a) The "existing commit" test is `git cat-file -e <hex>^{commit}`; git resolves a branch or tag whose NAME looks like hex, so a made-up id such as `deadbee` passes if such a branch exists. (b) Any commit object counts, including one on another branch or unreachable. (c) If `--root` is not a git checkout the check is skipped silently. (d) An untracked record counts. (e) A 7-hex prefix in the record matches a 40-hex handover commit (prefix match, git rejects ambiguous prefixes). Option injection is NOT possible: the record value must match `[0-9a-f]{7,40}` before it reaches git (tested `--help`, `-h`, `HEAD`, `main`, `HEAD~1`, `^{commit}`, command substitution: all rejected). Git `core.fsmonitor` in the root config did not run (only `rev-parse` and `cat-file` are used). | `r4-exp/f1.py`, `h1.py`. | Accepted: real HEAD, 7-hex abbreviation, other-branch commit, unreachable commit, hex-named branch with no such object, hex-named tag. Rejected: parent commit vs HEAD handover, non-existent hex, 6-hex. Docs (D9, trust-model) already say "existence only", "not checked that on this branch or committed". They do not mention (a), (c) or (e). | Use `git rev-parse --verify --quiet <hex>^{commit}` and compare the full resolved id with the handover's resolved id; fail when the root is not a git repo. Add (a), (c) to the doc. Low value; the author can cite a real commit anyway. |
| R4-05 | Low | Stale or loose documentation. (a) `docs/install-rollback-macos.md` line 3 says "round 3 pending"; traceability D9, D21, D24, D46 say "Round 3 pending/on the remediation commit pending" although round 3 is done and round 4 is this review. (b) "Manual fallback: `rm ~/.kiro/agents/adf-*.json ...`" also deletes the user's own `adf-*` files that ADF never installed and restores nothing. (c) D46 says rollback "undoes itself on failure"; true for exceptions and Ctrl-C, not for SIGTERM/SIGHUP/SIGKILL (R4-02). (d) Step 2 of the install guide ("Optional full backup") should be mandatory given R4-02. | Read the docs; (b) is by inspection of the command. | n/a | Fix wording after this review; make the backup step a requirement. |
| R4-06 | Info | `scan` runs exactly the program you name (argv list, no shell). Nothing beyond that program runs and ROOT is passed as one absolute argv element, so no argument injection (traced `r4-exp/sc/hostile.sh`: args were `version` and `detect --source <ROOT> --redact --no-banner --exit-code 2 --config <ROOT>/.gitleaks.toml [--no-git]`). Limits: the exit code of the `version` call is not checked; the first output line is printed raw (terminal escape sequences passed through, tested); any program that exits 0 yields "no leaks found"; `--timeout` is not exposed on the CLI (function default 300 s; the function-level timeout of 3 s worked and returned rc 1 in 3.5 s even with a backgrounded grandchild holding the pipes). Upstream, `detect` is deprecated since Gitleaks 8.19.0 but kept for compatibility ([release notes](https://github.com/gitleaks/gitleaks/releases/tag/v8.19.0), [PR 1504](https://github.com/gitleaks/gitleaks/pull/1504)). If a later version removes it the wrapper would print "error" and return 1, not a false pass (by code reading). | `r4-exp/e1.py`. | See left. | Optional: strip control characters, require version exit 0. Verify against a real Gitleaks before relying on it. |
| R4-07 | Info | Fail-safe refusals worth knowing: one foreign `adf-*.json` over 4 MiB makes `sync-kiro` and `status` exit 2 for the whole destination; an edited managed file grown above 4 MiB blocks `rollback` even with `--force` until it is shrunk; a managed file with mode 0o000 is refused (exit 2). Cap behaviour is exact: 4 MiB - 1 and 4 MiB back up with full length; 4 MiB + 1 exits 2, nothing written, for `install --force`, `sync --force` and `install-codex --force`. Rollback restores the 4 MiB file at full size. | `r4-exp/c1.py`. | Exit 2 each, no partial output. | None needed. |
| R4-08 | Info | After a forced install over an edited file, a second `rollback` needs `--force` because the restored user copy no longer matches the first install's recorded hash. Works as designed; `--force` saved the copy under `.adf-backup/rb-*` and restored the original. | `r4-exp/b2.py`. | Output: first rollback rc 0 (file V1), second rollback with `--force` rc 0 (file V0), rb dir present. | Mention in the guide. |
| R4-09 | Info | A second Ctrl-C during the undo is swallowed (undo catches `BaseException` per file, then re-raises only the first). Result is reported as incomplete when a file is affected. | By code reading (`adf.py` install/rollback undo loops). Not exercised. | n/a | Optional. |
| R4-10 | Info | Reservation store behaviour that is by design: any same-user process can `recover` an expired or corrupt reservation immediately; `--token` is visible in the process list (documented, env var preferred); `list`/`reserve` accept very large `--ttl` up to about 1e308 (finite, valid) and reject 0, negative and 10**400. | `r4-exp/d1.py`. | n/a | None. |
| R4-11 | Info | Test-suite gaps: M10, M10b, M15 survive (section 2). The `scan` tests use fake executables only. | `r4-exp/m1.py`. | n/a | Pin the removed `auth`/`pwd` behaviour in a test whichever way the owner decides in R4-03. |

## 4. Status of every R3 finding
Evidence: "old" = reproduced on 475c54a files in `r4-exp/old`; "new" = same steps on b38f7e4 (`r4-exp/new`), via `i1.py`, `j1.py`, `b4.py`, `d1.py`, `f1.py`.

| ID | Status | Evidence |
|---|---|---|
| R3-01 case-alias overwrite | Fixed | Old: second reserve of `alpha` printed `reserved`. New: `task alpha collides with existing task Alpha (ids are case-insensitive)`; `ALPHA` too. Bypass attempts: 24 racing reserves of `Same/same/SAME` gave exactly 1 winner and 1 file; a stray `Up.JSON` file made `reserve Up` return "file exists" (link never replaces); symlink, dangling symlink, directory and FIFO at the target name did not hang or write outside the state dir; non-ASCII, newline and slash ids rejected by `TASK_RE`. Trailing-dot id `Alpha.` is a distinct file on APFS (no alias). 16 racing path-overlap and 16 branch reserves: 1 winner each. |
| R3-02 overflow and recursion in reservations | Fixed | Old: `OverflowError` and `RecursionError` tracebacks, exit 1. New: file shown as corrupt+expired, exit 0, `reserve`/`recover` work. 300 corrupt files plus stale `.tmp` files: `list` 0.08 s. |
| R3-03 undo failure hidden | Fixed (messages) | Old: "install failed and was undone" while an edited file stayed replaced. New with the same injected persistent ENOSPC: `UNDO INCOMPLETE for adf-architect.json. Your originals are in …/.adf-backup`. Persistent write failure in rollback also reports `UNDO INCOMPLETE` and lists files; state stays consistent (manifest history not popped, so rollback can be retried). Transient failure fully undone. |
| R3-04 interrupt not undone | Partly fixed | Ctrl-C/`KeyboardInterrupt`: old left 3 files and no manifest; new restores "MINE", removes created files, re-raises. SIGTERM, SIGHUP and SIGKILL are not handled: R4-02. |
| R3-05 4 MiB silent truncation | Fixed | Old: 5 MiB file backed up as 4,194,304 bytes with exit 0. New: exit 2, nothing written, for install, sync, codex (exact-at-cap and cap-1 work; see R4-07). |
| R3-06 old manifest rejected, no recovery | Fixed (documented) | I installed with b2f979c, then new `rollback` and `install --force`: `invalid manifest (bad stamp)`, exit 1. The documented recovery (move `.adf-manifest` and `.adf-backup/` aside, re-install) worked: files reported `keep`, user's original remained in the moved backup. |
| R3-07 check crash on unhashable name | Fixed | Old: `TypeError`. New: `1 problem(s)`, exit 1, same for install. |
| R3-08 over/under redaction | Partly fixed | Prose no longer redacted (old: "the token is invalid today" became "the [REDACTED] today"). Five structured formats added. But 8 previously caught forms are now missed (R4-03), and the remaining misses listed in the trust model are accurate. ReDoS: 25 pathological inputs of about 1 MB each took 0.04 to 0.40 s (`g1.py`). |
| R3-09 scan wrapper overclaim | Fixed in code, unexecuted | Runs history then `--no-git`, prints path and version; fake-executable tests pass; real Gitleaks not run. See R4-06. |
| R3-10 allowlist and reservation text | Fixed | Allowlist now only `tests/test_coord.py` and `tests/test_round3.py`; `--source` stored redacted (old: stored raw). Owner, branch, worktree, paths still stored as given (documented). |
| R3-11 mode lost | Fixed with a new defect | 0600 file comes back 0600 (old: 0644). Sticky-bit case breaks the manifest: R4-01. Modes 0400 and 0000 handled (0400 round-trips; 0000 refused with exit 2). |
| R3-12 manifest recursion | Fixed | Old traceback; new `invalid manifest`, exit 1. |
| R3-13 reviewed commit not checked (Info) | Partly fixed | Existence check added; limits in R4-04. Review-record handling re-tested (section 6). |
| R3-14 leftover temp files (Info) | Not fixed, documented | Doc line added; manifest history is unbounded (code reading; a manifest over 4 MiB would be refused). |
| R3-15 mutants M5/M6 survive (Info) | Partly fixed | The new test exists but mutant M15 (same as old M5) still survives; behaviour is safe, test does not pin it. |

## 5. Installer, backup and rollback end to end (temp dirs, new code)
- Fresh install, re-install (no new history entry), `sync-kiro`, rollback: pass. Foreign files `kirocrew-a.json`, `other.json`, a user `AGENTS.md` and a foreign `adf-custom.json` were byte-identical after install, sync (foreign `adf-*` reported blocked and kept) and rollback.
- Forced install over edited files, two-level rollback, rollback after edits: edit refused with exit 2 and kept; `--force` saved the edit under `.adf-backup/rb-*` and restored. 53 assertions in `b1.py`: 51 pass; the 2 "failures" were my wrong expectation (see R4-08), not bugs.
- Objects at managed names (file symlink, dangling symlink, FIFO, directory, symlinked `.adf-manifest`, symlinked `.adf-backup`) with 6 commands each (install, install --force, sync --force, rollback, rollback --force, status): no traceback, no hang (20 s timeout), outside sentinel file unchanged.
- Parallel: 60 randomly chosen install/sync/rollback/status commands, 12 at a time, on one destination: 0 tracebacks, final manifest valid with 1 history entry, `status` ok, `kirocrew-z.json` untouched, no stray temp files. 18 parallel `install-codex` (a third with `--force`): 0 tracebacks, final `AGENTS.md` generated, exactly one `.bak-*` holding the user's original text.
- Failure injection on a copy: persistent EIO from write 1, 3, 8, 9 in install: "undone" or `UNDO INCOMPLETE` honestly reported; failure only at the last write (manifest save) with an edited file: `UNDO INCOMPLETE for adf-qa.json` and the original path named.
- Case-insensitive alias: a foreign `adf-QA.json` is conflict-protected, `--force` backs it up, rollback restores its content.
- Gaps: R4-01 (sticky bit) and R4-02 (signals). I did not run the real default destination; `adf.py install-kiro` without `--dest` targets `~/.kiro/agents` (by code reading).

## 6. Reservation integrity and review evidence
- Reservations: file mode 0600, `reservations/` and state dir 0700; 0777 state dir and 0775 `reservations/` are refused; wrong, empty or missing token refused; token not found in `list` output or in any state file (only the SHA-256); `recover` refused on a live reservation, works after expiry and for corrupt files, issues a new token, old token then fails; a symlink at a reservation name is treated as corrupt and `recover` replaced the link without touching its target (`/etc/hosts` unchanged); `activity.jsonl` symlink refused with an error and no write at the target. A 100,000-character owner was accepted.
- Review evidence (`h1.py`, 31 cases). Rejected: reviewer or session equal to the owner (also upper-cased), FAIL, duplicate headers (also repeated inside a code block), lowercase or punctuated verdict, CRLF, missing record, traversal, absolute path, other directory, `.md.txt` lookalike path, symlinked record or directory, FIFO, directory, invalid UTF-8, non-ASCII path, trailing evidence tokens, headers after the first 256 KiB, wrong commit, non-existent commit. Accepted: a valid record written by anyone; `PASS WITH CONDITIONS`; headers that appear only inside a fenced block or an HTML comment; a Cyrillic-lookalike reviewer name when the evidence uses the same lookalike; an untracked record.
- What the check CAN show: the handover and a file at a fixed path agree on reviewer, session, commit and verdict; the verdict is not FAIL; the reviewer string differs from the task owner string; the commit id names a git object (with the caveats in R4-04). What it CANNOT show: that the reviewer ran in a separate session, that the record text is honest or was not written by the author, that the reviewed commit is the code now on the branch, or that a human looked. `docs/trust-model.md` says this correctly.

## 7. Documentation claims against behaviour
| Claim | Result |
|---|---|
| D9 "tied to a record, commit and verdict … existence only" | Matches behaviour; add (a), (c), (e) of R4-04. Status Partial is right. |
| D20 "dir-fd `O_NOFOLLOW` I/O, per-destination lock, hashed backups, edit-safe rollback" | True in my runs; "not independently verified until round 3" is stale (R4-05). Not true for signals and the sticky bit. |
| D21 / D32 resume | Not exercised beyond reading code: commit and branch are regex-checked before reaching git; `--run` executes an operator-given shell command by design. Stale "Round 3 pending". |
| D24 reservations | True (case alias, create-only, token, 0700 dir). Local single-user only, as documented. |
| D33 "17 synthetic formats" and redaction text | The 17 formats pass; regressions not documented (R4-03). |
| D37 scan | Accurately says Gitleaks was never executed. I could not run it either. |
| D38 "127 tests" | Matches my run. |
| D46 rollback guide | Matches except signals and the `rm adf-*.json` fallback (R4-05). Exit-code claims held (0, 1, 2). |
| D49, D50 | Honest: "Partial", independence not provable. |
| `docs/trust-model.md`, adapter READMEs | Correctly say that kiro-cli loading, `allowedTools` enforcement and Codex reading `AGENTS.md` were never run. No claim of runtime validation that was not executed was found. Wording says "kirocrew agent validate … 0 problems" for the specs; I did not rerun it and rely on the round-3 record for that. |

### UNVERIFIED capabilities (nobody has executed these)
1. kiro-cli loading any `adf-*.json` spec and falling back or not on unknown keys.
2. kiro-cli enforcing `tools` or `allowedTools`, so whether the 5 write-capable roles can write or run commands without approval.
3. Codex reading the generated `AGENTS.md`, its size limits, and following the role prompts.
4. Gitleaks execution: the `detect` flags, `.gitleaks.toml` semantics, results on this repo.
5. Behaviour on filesystems other than APFS, flock on network or encrypted volumes, case-sensitive volumes.
6. Behaviour for other OS users, root, or concurrent processes that are not ADF (flock is advisory).
7. Real install into `~/.kiro/agents`, including a pre-existing mix of agents (only temp directories were used by author and reviewers).
8. Trello integration (no code exists), cross-machine logs, any multi-user identity.
9. SIGKILL/power-loss recovery (R4-02 shows it is not recovered automatically).
10. `kirocrew agent validate` at this commit (not run by me).

## 8. Remaining Low findings and pilot suitability
| ID | Blocks a controlled single-user macOS pilot? | Reason |
|---|---|---|
| R4-01 | No | Needs a sticky bit on one of the 8 managed file names; no data lost; fix is one expression. Fix before wider use. |
| R4-02 | No, if the mandatory pre-install copy is made | Needs a signal or crash during a forced install over edited files. Originals survive in `.adf-backup/<stamp>/`. |
| R4-03 | No | Redaction is hygiene, not a control; the operator must not rely on it. |
| R4-04 | No | Evidence check is advisory; a human must confirm independence anyway. |
| R4-05 | No | Documentation edits; make the backup step mandatory. |

## 9. Acceptance criteria
| Criterion | Result |
|---|---|
| No unresolved Critical/High/Medium security findings | Met: none found. Caveat: this is a sample-based review by a same-family agent. |
| No known unintended file modification or data-loss vulnerability | Met with conditions: no path found that destroys data or writes outside the destination. R4-02 leaves an untracked replaced file with the original kept only in an orphan backup folder; R4-01 can lock rollback out (recoverable by hand). Both are mitigated by the backup condition below. |
| All tests pass | Met: 127 of 127, `check` ok. |
| Install and rollback experiments succeed | Met for the scenarios in section 5, except R4-01 (sticky bit) and R4-02 (signals), which fail as described. |
| Remaining Low findings documented and assessed | Met: sections 3 and 8. |
| Unverified capabilities explicitly identified | Met: section 7. |

## 10. Verdict rationale and pilot conditions
READY WITH CONDITIONS. Every R3 fix except two held when I tried to bypass it, new defects are all Low, and the test suite fails when the protections are removed (15 of 19 mutants caught by their own test, 1 more by the full suite). The conditions exist because the unverified list (kiro-cli, Codex, Gitleaks) is long and R4-02 can leave an install half-applied.

Conditions for a controlled, single-operator macOS pilot:
1. Always pass an explicit `--dest`. First a scratch directory; for `~/.kiro/agents`, copy the whole directory first (`cp -Rp`), then `--dry-run`, then install without `--force`.
2. Do not use `--force` on files you edited unless the pre-install copy exists. Do not close the terminal or kill the process during an install. If it happens, look in `.adf-backup/` for the newest stamp directory and compare before re-running.
3. Do not put a sticky or other special mode on managed files. If `invalid manifest (bad backup_modes)` appears, move `.adf-manifest` aside as in the guide's recovery step; do not delete `.adf-backup/`.
4. Do not use `rm ~/.kiro/agents/adf-*.json` as the fallback if you keep your own `adf-*` agents.
5. Treat the five roles that list `fs_write` and `execute_bash` as able to change files and run commands, because `allowedTools` enforcement is unverified.
6. Treat redaction, review evidence and reservation tokens as hygiene, not as security controls. Run a real secret scanner yourself; do not trust `scan` output until you have run it against a real Gitleaks.
7. A human, not an agent session, must confirm reviewer independence before any record is used to mark work `reviewed`.
8. Recommended before the pilot (small): fix R4-01 and the SIGTERM/SIGHUP handler from R4-02, update the stale doc lines in R4-05, and re-run the suite.
