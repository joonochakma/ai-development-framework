import json, multiprocessing as mp, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import adf_coord as c


class Clock:
    def __init__(self): self.t = 1000.0
    def __call__(self): return self.t


def _worker(args):
    state, i = args
    ok, _ = c.Store(state).reserve("T1", f"agent{i}", ttl=600)
    return ok


def _worker_paths(args):
    state, i = args
    ok, _ = c.Store(state).reserve(f"task{i}", f"agent{i}", paths=["src/api"], ttl=600)
    return ok


class Reservations(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.clk = Clock()
        self.s = c.Store(self.t.name, now=self.clk)

    def tearDown(self): self.t.cleanup()

    def test_duplicate_blocked(self):
        self.assertTrue(self.s.reserve("A", "x")[0])
        ok, m = self.s.reserve("A", "y")
        self.assertFalse(ok); self.assertIn("held by x", m)

    def test_concurrent_same_task_one_winner(self):
        with mp.Pool(8) as p:
            r = p.map(_worker, [(self.t.name, i) for i in range(16)])
        self.assertEqual(sum(r), 1)

    def test_concurrent_overlapping_paths_one_winner(self):
        with mp.Pool(8) as p:
            r = p.map(_worker_paths, [(self.t.name, i) for i in range(16)])
        self.assertEqual(sum(r), 1)

    def test_conflicts_branch_worktree_paths(self):
        self.s.reserve("A", "x", branch="b1", worktree="/w1", paths=["src/api"])
        self.assertFalse(self.s.reserve("B", "y", branch="b1")[0])
        self.assertFalse(self.s.reserve("C", "y", worktree="/w1")[0])
        self.assertFalse(self.s.reserve("D", "y", paths=["src/api/v1"])[0])
        self.assertFalse(self.s.reserve("E", "y", paths=["src"])[0])
        self.assertTrue(self.s.reserve("F", "y", paths=["src/apix", "docs"])[0])

    def test_expiry_and_recovery(self):
        self.s.reserve("A", "x", branch="b1", paths=["p"], ttl=100)
        self.assertFalse(self.s.recover("A", "y")[0])  # still active
        self.clk.t += 101
        self.assertEqual(self.s.list()[0]["state"], "expired")
        self.assertFalse(self.s.reserve("A", "y")[0])  # no silent takeover
        self.assertFalse(self.s.renew("A", "x", token=self.s.last_token)[0])    # expired cannot be renewed
        self.assertTrue(self.s.reserve("B", "y", branch="b1", paths=["p"])[0])  # expired holds no branch/paths
        ok, m = self.s.recover("A", "z")
        self.assertFalse(ok); self.assertIn("cannot recover", m)

    def test_recover_logged(self):
        self.s.reserve("A", "x", ttl=10); self.clk.t += 11
        self.assertTrue(self.s.recover("A", "y")[0])
        r = self.s.list()[0]
        self.assertEqual((r["owner"], r["recovered_from"], r["state"]), ("y", "x", "active"))
        self.assertTrue(any(e["event"] == "recover" for e in self.s.read_log()))

    def test_renew_release_owner_only(self):
        self.s.reserve("A", "x", ttl=100); tok = self.s.last_token
        self.assertFalse(self.s.renew("A", "y", token=tok)[0]); self.assertFalse(self.s.release("A", "y", token=tok)[0])
        self.clk.t += 50
        self.assertTrue(self.s.renew("A", "x", ttl=100, token=tok)[0])
        self.clk.t += 99
        self.assertEqual(self.s.list()[0]["state"], "active")
        self.assertTrue(self.s.release("A", "x", token=tok)[0]); self.assertEqual(self.s.list(), [])

    def test_invalid_task_ids(self):
        for bad in ("../x", "a/b", "", ".hidden", "a b"):
            with self.assertRaises(ValueError): self.s.reserve(bad, "x")

    def test_corrupt_reservation_does_not_crash_and_blocks(self):
        (Path(self.t.name) / "reservations" / "A.json").write_text("{not json")
        self.assertFalse(self.s.reserve("A", "x")[0])
        self.assertTrue(self.s.reserve("B", "x")[0])


class ReservationHardening(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.clk = Clock(); self.s = c.Store(self.t.name, now=self.clk)

    def tearDown(self): self.t.cleanup()

    def test_f9_recover_checks_branch_and_worktree(self):
        self.s.reserve("A", "x", branch="main", worktree="/w", ttl=10); self.clk.t += 11
        self.assertTrue(self.s.reserve("B", "y", branch="main")[0])
        ok, m = self.s.recover("A", "z"); self.assertFalse(ok); self.assertIn("branch", m)
        self.s.release("B", "y")
        self.assertTrue(self.s.reserve("C", "y", worktree="/w")[0])
        ok, m = self.s.recover("A", "z"); self.assertFalse(ok); self.assertIn("worktree", m)

    def test_f10_paths_normalised(self):
        self.s.reserve("A", "x", paths=["src/a"])
        for p in ("./src/a", "src//a/../a", "src/a/"):
            self.assertFalse(self.s.reserve("B", "y", paths=[p])[0], p)
        for bad in ("", "/abs", "..", "../x", "."):
            with self.assertRaises(ValueError): self.s.reserve("B", "y", paths=[bad])

    def test_f16_bad_ttl_and_non_dict_file(self):
        for ttl in (0, -5):
            with self.assertRaises(ValueError): self.s.reserve("A", "x", ttl=ttl)
        (Path(self.t.name) / "reservations" / "Z.json").write_text("[]")
        self.assertTrue(self.s.reserve("B", "x")[0])
        self.assertFalse(self.s.reserve("Z", "x")[0])

    def test_f19_partial_log_line_tolerated(self):
        self.s.log("A", "dev", "in progress")
        with open(self.s.logf, "a") as f: f.write('{"ts": 1, "ev')
        self.assertEqual(len(self.s.read_log()), 1)


class Log(unittest.TestCase):
    def test_append_redact_validate(self):
        with tempfile.TemporaryDirectory() as t:
            s = c.Store(t)
            s.log("A", "dev", "in progress", note="token=abcdef123456 ghp_" + "a" * 24, tests="6 pass")
            s.log("A", "dev", "implemented")
            e = s.read_log()
            self.assertEqual(len(e), 2)
            self.assertNotIn("abcdef123456", json.dumps(e)); self.assertNotIn("ghp_a", json.dumps(e))
            with self.assertRaises(ValueError): s.log("A", "dev", "done")

    def test_concurrent_appends_stay_valid_json(self):
        with tempfile.TemporaryDirectory() as t:
            with mp.Pool(4) as p:
                p.map(_logw, [(t, i) for i in range(40)])
            self.assertEqual(len(c.Store(t).read_log()), 40)


def _logw(a):
    c.Store(a[0]).log(f"T{a[1]}", "ag", "in progress", note="x" * 500)


GOOD = """# Handover
- Task ID / reservation owner: T1 / dev
- Repository / branch / commit: repo / feature/x / {commit}
- Working tree status: clean
- Scope and acceptance criteria: s
- Changes and decisions: d
- Commands and actual results: tests pass
- Independent review evidence: {rev}
- Blockers and next action: none
- Usage metrics (unknown if unavailable): unknown
- Status (in progress / implemented / reviewed / merged / deployed): {st}
"""


class Handover(unittest.TestCase):
    def v(self, st="implemented", rev="none", commit="abc1234"):
        return c.validate_handover(GOOD.format(st=st, rev=rev, commit=commit))

    def test_valid(self): self.assertEqual(self.v(), [])

    def test_template_itself_is_structurally_incomplete(self):
        self.assertTrue(any("empty field" in e for e in c.validate_handover((ROOT / "templates/handover.md").read_text())))

    def test_missing_field(self):
        t = GOOD.format(st="implemented", rev="x", commit="abc1234").replace("- Working tree status: clean\n", "")
        self.assertIn("missing field: Working tree status", c.validate_handover(t))

    def test_bad_status(self): self.assertTrue(self.v(st="done"))

    def test_reviewed_needs_structured_independent_evidence(self):
        for rev in ("none", "pending", "Self-review by author", "", "n/a", "ok", "yes", "LGTM", "reviewed by me", "N.A.",
                    "nothing", "independent review: not started", "not reviewed", "no independent review", "unavailable",
                    "the developer agent checked it"):
            self.assertTrue(any("requires evidence" in e for e in self.v(st="reviewed", rev=rev)), rev)
        self.assertTrue(self.v(st="merged", rev="none"))
        # reviewer equal to the owner is rejected
        self.assertTrue(any("differ" in e for e in self.v(st="reviewed", rev="reviewer=dev session=s record=docs/review/review-record.md")))
        # structured evidence without a repository root cannot be verified
        good = "reviewer=rev1 session=s1 record=docs/review/review-record.md"
        self.assertTrue(any("without a repository root" in e for e in self.v(st="reviewed", rev=good)))

    def test_duplicate_field_rejected(self):
        txt = GOOD.format(st="implemented", rev="x", commit="abc1234") + "- Independent review evidence: approved by R2\n"
        self.assertIn("duplicate field: Independent review evidence", c.validate_handover(txt))

    def test_status_word_boundary_and_weak_results(self):
        self.assertTrue(self.v(st="reviewedXYZ garbage"))
        for res in ("none", "not run", "N/A", "pending"):
            t = GOOD.format(st="implemented", rev="x", commit="abc1234").replace("tests pass", res)
            self.assertTrue(any("actual command results" in e for e in c.validate_handover(t)), res)
        t = GOOD.format(st="implemented", rev="x", commit="abc1234").replace("- Independent review evidence: x", "- Independent review evidence: reviewer=Bob (authored by Alice) session=s record=r")
        self.assertEqual(c.validate_handover(t), [])

    def test_redaction_patterns(self):
        for s in ("AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMIK7MDENGbPxRfiCYEXAMPLEKEY", "sk-proj-abcdefghijklmnop1234", "glpat-abcdefghijklmnop12", "github_pat_" + "A" * 24):
            self.assertIn("[REDACTED]", c.redact(s), s)

    def test_secret_detected(self):
        t = GOOD.format(st="implemented", rev="x", commit="abc1234") + "\npassword=hunter22222\n"
        self.assertIn("possible secret in handover", c.validate_handover(t))

    def test_real_handover_parses(self):
        errs = c.validate_handover((ROOT / "docs/handovers/2026-11-30-framework-v1.md").read_text())
        self.assertEqual([e for e in errs if "secret" in e], [])


def git(d, *a): return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, check=True).stdout.strip()


RECORD = "# Review\n- Reviewer: rev1\n- Session: s1\n- Reviewed commit: abc1234\n- Verdict: {v}\n"
EVID = "reviewer=rev1 session=s1 record={rec}"


class ReviewIntegrity(unittest.TestCase):
    """Round-2 finding N7: evidence must point at a real, well-formed record inside docs/review/."""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.r = Path(self.t.name)
        (self.r / "docs/review").mkdir(parents=True)

    def tearDown(self): self.t.cleanup()

    def put(self, name="review-record.md", v="PASS", text=None):
        (self.r / "docs/review" / name).write_text(RECORD.format(v=v) if text is None else text)

    def v(self, rec="docs/review/review-record.md", commit="abc1234def", st="reviewed", owner="dev"):
        txt = GOOD.format(st=st, rev=EVID.format(rec=rec), commit=commit).replace("T1 / dev", f"T1 / {owner}")
        return c.validate_handover(txt, self.r)

    def test_valid_record(self):
        self.put(); self.assertEqual(self.v(), [])
        self.put(v="PASS WITH CONDITIONS"); self.assertEqual(self.v(), [])

    def test_absolute_traversal_and_unrelated_paths_rejected(self):
        self.put()
        (self.r / "README.md").write_text(RECORD.format(v="PASS"))
        (self.r / "docs/review/review-package.md").write_text(RECORD.format(v="PASS"))
        for rec in ("/etc/hosts", "../../../../etc/hosts", "docs/review/../../README.md", "README.md",
                    "docs/review/review-package.md", "docs/review/sub/review-record.md", "docs/review/review-record.md/",
                    "docs/review/review-record.txt", "docs/other/review-record.md"):
            self.assertTrue(any("review record" in e for e in self.v(rec=rec)), rec)

    def test_symlinked_record_and_directory_rejected(self):
        outside = self.r / "outside.md"; outside.write_text(RECORD.format(v="PASS"))
        (self.r / "docs/review/review-record-link.md").symlink_to(outside)
        self.assertTrue(any("symlink" in e for e in self.v(rec="docs/review/review-record-link.md")))
        import shutil
        shutil.move(str(self.r / "docs/review"), str(self.r / "elsewhere")); (self.r / "docs/review").symlink_to(self.r / "elsewhere")
        (self.r / "elsewhere/review-record.md").write_text(RECORD.format(v="PASS"))
        self.assertTrue(any("symlink" in e for e in self.v()))

    def test_content_must_match(self):
        self.put(text="just some words")
        self.assertTrue(any("missing field" in e for e in self.v()))
        self.put(text=RECORD.format(v="PASS") + "- Verdict: FAIL\n")
        self.assertTrue(any("repeats field" in e for e in self.v()))
        self.put(v="LGTM"); self.assertTrue(any("verdict must be" in e for e in self.v()))
        self.put(v="FAIL"); self.assertTrue(any("FAIL" in e for e in self.v()))
        self.put(); self.assertTrue(any("not the handover commit" in e for e in self.v(commit="ffffffff")))
        self.put(text=RECORD.format(v="PASS").replace("abc1234", "not-a-hash"))
        self.assertTrue(any("not a hex hash" in e for e in self.v()))

    def test_identity_must_match_and_differ_from_owner(self):
        self.put()
        txt = GOOD.format(st="reviewed", rev="reviewer=other session=s1 record=docs/review/review-record.md", commit="abc1234")
        self.assertTrue(any("does not match" in e for e in c.validate_handover(txt, self.r)))
        self.assertTrue(any("differ" in e for e in self.v(owner="rev1")))

    def test_cli_prints_independence_caveat(self):
        import contextlib, io
        self.put()
        h = self.r / "h.md"; h.write_text(GOOD.format(st="reviewed", rev=EVID.format(rec="docs/review/review-record.md"), commit="abc1234def"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(c.main(["validate-handover", str(h), "--root", str(self.r)]), 0)
        self.assertIn("cannot prove", out.getvalue())


class Resume(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); d = self.t.name
        git(d, "init", "-q", "-b", "feature/x")
        git(d, "config", "user.email", "t@t"); git(d, "config", "user.name", "t")
        (Path(d) / "f").write_text("1"); git(d, "add", "f"); git(d, "commit", "-qm", "1")
        self.c1 = git(d, "rev-parse", "--short", "HEAD")

    def tearDown(self): self.t.cleanup()

    def h(self, commit=None, branch="feature/x"):
        return GOOD.format(st="implemented", rev="x", commit=commit or self.c1).replace("feature/x", branch)

    def test_ok(self):
        ok, f = c.resume_check(self.h(), self.t.name, run="true")
        self.assertTrue(ok, f)

    def test_dirty_branch_commit_tests(self):
        d = self.t.name
        (Path(d) / "g").write_text("x")
        self.assertFalse(c.resume_check(self.h(), d)[0])
        (Path(d) / "g").unlink()
        self.assertFalse(c.resume_check(self.h(branch="other"), d)[0])
        self.assertFalse(c.resume_check(self.h(commit="deadbee"), d)[0])
        self.assertFalse(c.resume_check(self.h(), d, run="false")[0])

    def test_f11_unparseable_branch_and_detached(self):
        d = self.t.name
        h = GOOD.format(st="implemented", rev="x", commit=self.c1).replace("repo / feature/x / " + self.c1, "main / " + self.c1)
        ok, f = c.resume_check(h, d)
        self.assertFalse(ok); self.assertIn("handover has no parseable branch", f)
        git(d, "checkout", "-q", "--detach")
        ok, f = c.resume_check(self.h(branch="HEAD"), d)
        self.assertFalse(ok); self.assertIn("detached HEAD", f)

    def test_head_ahead_reports_count(self):
        d = self.t.name
        (Path(d) / "f").write_text("2"); git(d, "commit", "-qam", "2")
        ok, f = c.resume_check(self.h(), d)
        self.assertTrue(ok); self.assertTrue(any("1 commit(s) since handover" in x for x in f))

    def test_run_timeout(self):
        ok, f = c.resume_check(self.h(), self.t.name, run="sleep 5", timeout=1)
        self.assertFalse(ok); self.assertTrue(any("timed out" in x for x in f))

    def test_head_ahead_of_handover_is_ok_and_not_a_repo(self):
        d = self.t.name
        (Path(d) / "f").write_text("2"); git(d, "commit", "-qam", "2")
        self.assertTrue(c.resume_check(self.h(), d)[0])
        with tempfile.TemporaryDirectory() as e:
            self.assertEqual(c.resume_check(self.h(), e), (False, ["not a git repository"]))


class Cli(unittest.TestCase):
    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as t:
            a = ["--state", t]
            self.assertEqual(c.main(a + ["reserve", "--task", "A", "--owner", "x"]), 0)
            self.assertEqual(c.main(a + ["reserve", "--task", "A", "--owner", "y"]), 2)
            self.assertEqual(c.main(a + ["reserve", "--task", "../A", "--owner", "y"]), 1)
            self.assertEqual(c.main(a + ["release", "--task", "A", "--owner", "x"]), 2)  # no token: not verified
            self.assertEqual(c.main(a + ["release", "--task", "A", "--owner", "x", "--token", "wrong"]), 2)

    def test_token_flow_via_cli_and_env(self):
        import contextlib, io, os
        with tempfile.TemporaryDirectory() as t:
            a = ["--state", t]; out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(c.main(a + ["reserve", "--task", "A", "--owner", "x", "--print-token"]), 0)
            tok = [l.split()[1] for l in out.getvalue().splitlines() if l.startswith("token: ")][0]
            self.assertNotIn(tok, json.dumps(c.Store(t).list()))                       # never listed
            self.assertNotIn(tok, (Path(t) / "reservations/A.json").read_text())      # only its hash is stored
            os.environ[c.TOKEN_ENV] = tok
            try:
                self.assertEqual(c.main(a + ["renew", "--task", "A", "--owner", "x"]), 0)
                self.assertEqual(c.main(a + ["release", "--task", "A", "--owner", "x"]), 0)
            finally:
                del os.environ[c.TOKEN_ENV]


class TokenHandling(unittest.TestCase):
    """Round-5 finding L4: the token must not reach stdout, logs, lists or spawn text by default."""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.a = ["--state", self.t.name]

    def tearDown(self): self.t.cleanup()

    def run_cli(self, *args):
        import contextlib, io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = c.main(self.a + list(args))
        return rc, out.getvalue()

    def test_default_reserve_writes_a_private_file_and_prints_no_token(self):
        import os, stat
        rc, out = self.run_cli("reserve", "--task", "A", "--owner", "x")
        self.assertEqual(rc, 0)
        path = Path(self.t.name) / "tokens" / "A.token"
        tok = path.read_text().strip()
        self.assertRegex(tok, r"^[0-9a-f]{32}$")
        self.assertNotIn(tok, out)
        self.assertIn(str(path), out)
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(path.parent).st_mode) & 0o077, 0)
        for f in (Path(self.t.name) / "activity.jsonl", Path(self.t.name) / "reservations" / "A.json"):
            self.assertNotIn(tok, f.read_text(), f)
        rc, listed = self.run_cli("list")
        self.assertNotIn(tok, listed)

    def test_renew_and_release_with_token_file_then_file_is_removed(self):
        self.run_cli("reserve", "--task", "A", "--owner", "x")
        path = str(Path(self.t.name) / "tokens" / "A.token")
        self.assertEqual(self.run_cli("renew", "--task", "A", "--owner", "x", "--token-file", path)[0], 0)
        self.assertEqual(self.run_cli("release", "--task", "A", "--owner", "y", "--token-file", path)[0], 2)  # wrong owner
        self.assertTrue(Path(path).exists())
        self.assertEqual(self.run_cli("release", "--task", "A", "--owner", "x", "--token-file", path)[0], 0)
        self.assertFalse(Path(path).exists())

    def test_token_file_is_never_read_implicitly(self):
        self.run_cli("reserve", "--task", "A", "--owner", "x")
        rc, out = self.run_cli("release", "--task", "A", "--owner", "x")
        self.assertEqual(rc, 2); self.assertIn("ownership not verified", out)

    def test_recover_writes_a_new_token_file_and_old_token_fails(self):
        clk = Clock(); s = c.Store(self.t.name, now=clk)
        self.run_cli("reserve", "--task", "A", "--owner", "x", "--ttl", "1")
        path = Path(self.t.name) / "tokens" / "A.token"
        old = path.read_text().strip()
        import time; time.sleep(1.2)
        rc, out = self.run_cli("recover", "--task", "A", "--by", "y")
        self.assertEqual(rc, 0)
        new = path.read_text().strip()
        self.assertNotEqual(old, new); self.assertNotIn(new, out)
        self.assertEqual(self.run_cli("release", "--task", "A", "--owner", "y", "--token", old)[0], 2)
        self.assertEqual(self.run_cli("release", "--task", "A", "--owner", "y", "--token-file", str(path))[0], 0)

    def test_custom_token_file_folder_must_be_private(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            os.chmod(d, 0o755)
            rc, out = self.run_cli("reserve", "--task", "A", "--owner", "x", "--token-file", f"{d}/a.token")
            self.assertEqual(rc, 1); self.assertIn("mode 0700", out)
            os.chmod(d, 0o700)
            rc, out = self.run_cli("reserve", "--task", "B", "--owner", "x", "--token-file", f"{d}/b.token")
            self.assertEqual(rc, 0); self.assertTrue(Path(d, "b.token").is_file())

    def test_symlinked_or_malformed_token_files_are_refused(self):
        import os
        self.run_cli("reserve", "--task", "A", "--owner", "x")
        tokdir = Path(self.t.name) / "tokens"
        (tokdir / "bad.token").write_text("not a token\n")
        self.assertEqual(self.run_cli("release", "--task", "A", "--owner", "x", "--token-file", str(tokdir / "bad.token"))[0], 1)
        os.symlink(tokdir / "A.token", tokdir / "link.token")
        self.assertEqual(self.run_cli("release", "--task", "A", "--owner", "x", "--token-file", str(tokdir / "link.token"))[0], 1)
        self.assertEqual(len(c.Store(self.t.name).list()), 1)

    def test_conflicting_token_options_are_refused(self):
        rc, _ = self.run_cli("reserve", "--task", "A", "--owner", "x", "--print-token", "--token-file", "/tmp/x")
        self.assertEqual(rc, 1)
        rc, _ = self.run_cli("release", "--task", "A", "--owner", "x", "--token", "a" * 32, "--token-file", "/tmp/x")
        self.assertEqual(rc, 1)

    def test_pm_delegation_doc_never_puts_the_token_in_spawn_text(self):
        doc = (ROOT / "docs/pm-delegation.md").read_text()
        self.assertNotIn("Pass the token only in the task text", doc)
        self.assertIn("--token-file", doc)


class OwnershipAndSchema(unittest.TestCase):
    """Round-2 findings N5, N6, N2 (state store)."""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.clk = Clock(); self.s = c.Store(self.t.name, now=self.clk)
        self.res = Path(self.t.name) / "reservations"

    def tearDown(self): self.t.cleanup()

    def test_n5_release_and_renew_need_the_token(self):
        self.s.reserve("A", "alice", ttl=100); tok = self.s.last_token
        self.assertFalse(self.s.release("A", "alice")[0])                       # label alone is not enough
        self.assertFalse(self.s.release("A", "alice", token="0" * 32)[0])
        self.assertFalse(self.s.renew("A", "alice", token=None)[0])
        self.assertFalse(self.s.release("A", "mallory", token=tok)[0])          # token with the wrong label
        self.assertEqual(len(self.s.list()), 1)
        self.assertTrue(self.s.release("A", "alice", token=tok)[0])

    def test_n5_recover_only_when_expired_and_rotates_token(self):
        self.s.reserve("A", "alice", ttl=100); old = self.s.last_token
        self.assertFalse(self.s.recover("A", "mallory")[0])                     # active: cannot be taken
        self.clk.t += 101
        self.assertTrue(self.s.recover("A", "mallory")[0]); new = self.s.last_token
        self.assertNotEqual(old, new)
        self.assertFalse(self.s.release("A", "alice", token=old)[0])
        self.assertFalse(self.s.release("A", "mallory", token=old)[0])
        self.assertTrue(self.s.release("A", "mallory", token=new)[0])

    def test_n5_state_dir_is_private_and_unsafe_dirs_refused(self):
        import os, stat
        with tempfile.TemporaryDirectory() as p:
            s2 = c.Store(Path(p) / "fresh")
            self.assertEqual(stat.S_IMODE(os.stat(s2.dir).st_mode) & 0o077, 0)
            self.s.reserve("A", "x")
            self.assertEqual(stat.S_IMODE(os.stat(self.res / "A.json").st_mode) & 0o077, 0)
            open_dir = Path(p) / "open"; open_dir.mkdir(); os.chmod(open_dir, 0o777)
            with self.assertRaises(ValueError): c.Store(open_dir)
            link = Path(p) / "link"; link.symlink_to(self.t.name)
            with self.assertRaises(ValueError): c.Store(link)

    def test_n6_malformed_reservation_files_never_crash(self):
        bad = ['{}', '{"owner":"a","expires":"never"}', '{"owner":"a","expires":null}', '[]', '"x"', 'null', '{"task":"E1"}',
               json.dumps({"task": "E1", "owner": 5, "created": 1, "expires": 2, "token_hash": "0" * 64, "paths": [], "branch": None}),
               json.dumps({"task": "E1", "owner": "a", "created": 1, "expires": float("inf"), "token_hash": "0" * 64, "paths": []}),
               json.dumps({"task": "E1", "owner": "a", "created": 1, "expires": 9, "token_hash": "zz", "paths": []}),
               json.dumps({"task": "E1", "owner": "a", "created": 1, "expires": 9, "token_hash": "0" * 64, "paths": [1]}),
               json.dumps({"task": "OTHER", "owner": "a", "created": 1, "expires": 1e12, "token_hash": "0" * 64, "paths": []})]
        for body in bad:
            (self.res / "E1.json").write_text(body)
            self.assertFalse(self.s.reserve("E1", "x")[0], body)                # blocked, not crashed
            self.assertEqual(self.s.list()[0]["state"], "expired", body)
            self.assertFalse(self.s.release("E1", "x", token="t")[0])
            self.assertFalse(self.s.renew("E1", "x", token="t")[0])
            self.assertTrue(self.s.reserve("Other", "y")[0], body); self.s.release("Other", "y", token=self.s.last_token)
            self.assertTrue(self.s.recover("E1", "z")[0], body)                 # corrupt counts as expired: recoverable
            self.assertTrue(c.valid_reservation("E1", json.loads((self.res / "E1.json").read_text())))
            (self.res / "E1.json").unlink()

    def test_n2_symlinked_temp_and_reservation_files_never_followed(self):
        outside = Path(self.t.name).parent / "adf-outside-target.txt"; outside.write_text("keep")
        try:
            for tmp in self.res.glob(".*"): tmp.unlink()
            (self.res / ".A.tmp").symlink_to(outside)                           # the old predictable temp name
            self.assertTrue(self.s.reserve("A", "x")[0])
            self.assertEqual(outside.read_text(), "keep")
            (self.res / "L.json").symlink_to(outside)
            self.assertFalse(self.s.reserve("L", "x")[0])                       # symlink treated as corrupt
            self.assertEqual(outside.read_text(), "keep")
            self.clk.t += 10 ** 6
            self.assertTrue(self.s.recover("L", "y")[0])                        # replaces the link itself
            self.assertEqual(outside.read_text(), "keep"); self.assertFalse((self.res / "L.json").is_symlink())
        finally:
            outside.unlink()

    def test_n2_lock_and_log_symlinks_refused(self):
        outside = Path(self.t.name).parent / "adf-outside-log.txt"; outside.write_text("keep")
        try:
            (Path(self.t.name) / "activity.jsonl").symlink_to(outside)
            with self.assertRaises(OSError): self.s.log("A", "dev", "in progress")
            self.assertEqual(outside.read_text(), "keep")
        finally:
            outside.unlink()

    def test_main_reports_unsafe_state_as_exit_1(self):
        with tempfile.TemporaryDirectory() as p:
            link = Path(p) / "l"; link.symlink_to(p)
            self.assertEqual(c.main(["--state", str(link), "list"]), 1)


def _synthetic():
    """Fake credentials built at runtime so no scanner flags this file. None of them is a real credential."""
    return {
        "aws access key id": "AK" + "IA" + "IOSFODNN7EXAMPLE",
        "aws temporary key id": "AS" + "IA" + "IOSFODNN7EXAMPLE",
        "aws secret in context": "aws_secret_access_key = " + "wJalrXUtnFEMI" + "/K7MDENG/bPxRfiCYEXAMPLEKEY",
        "github oauth": "gh" + "o_" + "a" * 36, "github server": "gh" + "s_" + "a" * 36, "github pat": "github" + "_pat_" + "A" * 24,
        "slack": "xo" + "xs-" + "1234567890-abcdefghij", "stripe": "sk" + "_live_" + "a" * 24,
        "google": "AI" + "za" + "B" * 35,
        "jwt": "ey" + "JhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0In0.abcdefghijklmnop",
        "db url": "postgres://admin:" + "Sup3rS3cret" + "@db.example.com/x",
        "short password": "password: " + "abc12", "json password": '{"password":"' + "hunter2hunter2" + '"}',
        "spoken key": "api key is " + "12345abcdef", "npm": "np" + "m_" + "a" * 36,
        "private key block": "-----BEGIN RSA PRIV" + "ATE KEY-----\nMIIBOgIBAAJBAKj34G\n-----END RSA PRIV" + "ATE KEY-----",
        "bearer": "Authorization: Bear" + "er " + "abcdefghijklmnop1234",
    }


class Redaction(unittest.TestCase):
    """Round-2 finding N8. Redaction is best effort and is not a substitute for a secret scanner."""
    def test_synthetic_credentials_are_redacted(self):
        for name, s in _synthetic().items():
            out = c.redact("note: " + s + " end")
            self.assertIn("[REDACTED]", out, name)
            tail = s.split()[-1].strip('"}').split("@")[0].split("=")[-1]
            self.assertNotIn(tail[-12:], out, name)

    def test_private_key_body_is_removed(self):
        out = c.redact(_synthetic()["private key block"])
        self.assertNotIn("MIIBOg", out)

    def test_known_limits_are_documented_not_hidden(self):
        # a bare 40-char hex/base64 string with no context is NOT detected; this test pins the documented limit
        self.assertEqual(c.redact("a" * 40), "a" * 40)

    def test_handover_scan_flags_synthetic(self):
        for name, s in _synthetic().items():
            t = GOOD.format(st="implemented", rev="x", commit="abc1234").replace("tests pass", "tests pass " + s)
            self.assertIn("possible secret in handover", c.validate_handover(t), name)

    def test_log_redacts_all_string_fields(self):
        with tempfile.TemporaryDirectory() as t:
            s = c.Store(t); sec = _synthetic()["github oauth"]
            s.log("A", "dev", "in progress", note=sec, tests=sec, review=sec, branch=sec, commit=sec, repo=sec)
            self.assertNotIn(sec, (Path(t) / "activity.jsonl").read_text())


if __name__ == "__main__":
    unittest.main()
