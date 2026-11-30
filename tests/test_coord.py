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
        self.assertFalse(self.s.renew("A", "x")[0])    # expired cannot be renewed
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
        self.s.reserve("A", "x", ttl=100)
        self.assertFalse(self.s.renew("A", "y")[0]); self.assertFalse(self.s.release("A", "y")[0])
        self.clk.t += 50
        self.assertTrue(self.s.renew("A", "x", ttl=100)[0])
        self.clk.t += 99
        self.assertEqual(self.s.list()[0]["state"], "active")
        self.assertTrue(self.s.release("A", "x")[0]); self.assertEqual(self.s.list(), [])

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
        good = "reviewer=sess-rev1 session=6d8ce479 record=docs/review/review-record.md"
        self.assertEqual(self.v(st="reviewed", rev=good), [])
        self.assertTrue(self.v(st="merged", rev="none"))
        # reviewer equal to the owner is rejected
        self.assertTrue(any("differ" in e for e in self.v(st="reviewed", rev="reviewer=dev session=s record=r.md")))

    def test_review_record_must_exist(self):
        good = "reviewer=rev session=s1 record=docs/x.md"
        with tempfile.TemporaryDirectory() as t:
            txt = GOOD.format(st="reviewed", rev=good, commit="abc1234")
            self.assertTrue(any("not found" in e for e in c.validate_handover(txt, t)))
            (Path(t) / "docs").mkdir(); (Path(t) / "docs/x.md").write_text("r")
            self.assertEqual(c.validate_handover(txt, t), [])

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
            self.assertEqual(c.main(a + ["release", "--task", "A", "--owner", "x"]), 0)


if __name__ == "__main__":
    unittest.main()
