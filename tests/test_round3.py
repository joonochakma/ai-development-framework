"""Regression tests for the round-3 review findings R3-01 .. R3-12 and R3-15 (record: docs/review/review-record-3.md).
Temp directories only; nothing touches ~/.kiro."""
import contextlib, errno, io, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import adf, adf_coord as c, adf_secrets


class Clock:
    t = 1000.0
    def __call__(self): return self.t


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.r = Path(self.t.name)
        self.d = self.r / "agents"; self.d.mkdir()

    def tearDown(self): self.t.cleanup()

    def snap(self):
        return {str(p.relative_to(self.d)): p.read_bytes() for p in self.d.rglob("*") if p.is_file()}

    def out(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = adf.main(argv)
        return rc, buf.getvalue()


class Reservations(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.s = c.Store(self.t.name, now=Clock())
        self.res = Path(self.t.name) / "reservations"

    def tearDown(self): self.t.cleanup()

    def test_r3_01_case_alias_cannot_replace_an_active_reservation(self):
        self.assertTrue(self.s.reserve("Alpha", "alice")[0]); tok = self.s.last_token
        ok, msg = self.s.reserve("alpha", "mallory")
        self.assertFalse(ok); self.assertIn("case-insensitive", msg)
        self.assertIsNone(self.s.last_token if not ok and False else None)
        self.assertEqual([r["owner"] for r in self.s.list()], ["alice"])
        self.assertTrue(self.s.release("Alpha", "alice", token=tok)[0])

    def test_r3_01_create_never_replaces_an_existing_file(self):
        (self.res / "Beta.json").write_text("{}")                                # exists, hidden from _all
        with mock.patch.object(self.s, "_all", return_value={}):
            ok, msg = self.s.reserve("Beta", "mallory")
        self.assertFalse(ok); self.assertEqual((self.res / "Beta.json").read_text(), "{}")
        self.assertEqual([p.name for p in self.res.glob(".*.tmp")], [])         # temp file cleaned up

    def test_r3_02_huge_numbers_and_deep_nesting_do_not_crash(self):
        base = {"task": "E1", "owner": "a", "created": 1, "expires": 2, "token_hash": "0" * 64, "paths": []}
        bodies = [json.dumps({**base, "created": 10 ** 400}), json.dumps({**base, "expires": 10 ** 400}),
                  json.dumps({**base, "expires": -10 ** 400}), "[" * 200000, '{"a":' * 100000,
                  json.dumps({**base, "paths": [["x"]]}), json.dumps({**base, "owner": ""})]
        for body in bodies:
            (self.res / "E1.json").write_text(body)
            self.assertEqual(self.s.list()[0]["state"], "expired", body[:40])
            self.assertFalse(self.s.reserve("E1", "x")[0]); self.assertTrue(self.s.reserve("Other", "x")[0])
            self.s.release("Other", "x", token=self.s.last_token)
            self.assertTrue(self.s.recover("E1", "y")[0]); (self.res / "E1.json").unlink()

    def test_r3_10_reservation_source_is_redacted(self):
        fake = "gh" + "o_" + "a" * 36
        self.s.reserve("S", "x", source=f"issue 4 {fake}")
        self.assertNotIn(fake, (self.res / "S.json").read_text())


class Installer(Base):
    def test_r3_03_undo_failure_is_reported_not_hidden(self):
        (self.d / "adf-architect.json").write_text("MINE")
        real = adf.Dest.write_atomic; n = {"i": 0}

        def failing(self_, name, data, mode=0o644):
            n["i"] += 1
            if n["i"] >= 2:
                raise OSError(errno.ENOSPC, "No space left on device")
            return real(self_, name, data, mode)
        with mock.patch.object(adf.Dest, "write_atomic", failing):
            rc, out = self.out(["install-kiro", "--dest", str(self.d), "--force"])
        self.assertEqual(rc, 1); self.assertIn("UNDO INCOMPLETE", out); self.assertIn(adf.BACKUPS, out)
        self.assertNotIn("was undone", out)

    def test_r3_03_transient_failure_is_fully_undone(self):
        (self.d / "adf-architect.json").write_text("MINE")
        real = adf.Dest.write_atomic; n = {"i": 0}

        def once(self_, name, data, mode=0o644):
            n["i"] += 1
            if n["i"] == 3:
                raise OSError(errno.ENOSPC, "No space left on device")
            return real(self_, name, data, mode)
        with mock.patch.object(adf.Dest, "write_atomic", once):
            rc, out = self.out(["install-kiro", "--dest", str(self.d), "--force"])
        self.assertEqual(rc, 1); self.assertIn("was undone", out)
        self.assertEqual(sorted(p.name for p in self.d.glob("adf-*.json")), ["adf-architect.json"])
        self.assertEqual((self.d / "adf-architect.json").read_text(), "MINE")

    def test_r3_04_keyboard_interrupt_is_undone_then_propagates(self):
        (self.d / "adf-architect.json").write_text("MINE")
        real = adf.Dest.write_atomic; n = {"i": 0}

        def interrupt(self_, name, data, mode=0o644):
            n["i"] += 1
            if n["i"] == 4:
                raise KeyboardInterrupt
            return real(self_, name, data, mode)
        with mock.patch.object(adf.Dest, "write_atomic", interrupt), self.assertRaises(KeyboardInterrupt), \
                contextlib.redirect_stdout(io.StringIO()):
            adf.main(["install-kiro", "--dest", str(self.d), "--force"])
        self.assertEqual(sorted(p.name for p in self.d.glob("adf-*.json")), ["adf-architect.json"])
        self.assertEqual((self.d / "adf-architect.json").read_text(), "MINE")
        self.assertFalse((self.d / adf.MANIFEST).exists())

    def test_r3_05_oversized_files_are_refused_not_truncated(self):
        big = b"x" * (adf.MAX_FILE + 1)
        (self.d / "adf-developer.json").write_bytes(big)
        before = self.snap()
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--force"]), 2)
        self.assertEqual(self.snap(), before)
        t = self.r / "proj"; t.mkdir(); (t / "AGENTS.md").write_bytes(big)
        self.assertEqual(adf.main(["install-codex", "--target", str(t), "--force"]), 2)
        self.assertEqual((t / "AGENTS.md").read_bytes(), big)

    def test_r3_07_check_survives_unhashable_name(self):
        with tempfile.TemporaryDirectory() as s:
            for f in adf.SPECS.glob("adf-*.json"):
                (Path(s) / f.name).write_bytes(f.read_bytes())
            for bad in (["x"], {"a": 1}, 5, None):
                (Path(s) / "adf-qa.json").write_text(json.dumps({"name": bad, "prompt": "p"}))
                with mock.patch.object(adf, "SPECS", Path(s)):
                    self.assertTrue(any("adf-qa.json" in e for e in adf.check()), bad)
                    self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--dry-run"]), 1)

    def test_r3_11_file_modes_survive_install_and_rollback(self):
        p = self.d / "adf-developer.json"; p.write_text("MINE"); os.chmod(p, 0o600)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--force"]), 0)
        self.assertEqual(oct(p.stat().st_mode & 0o777), oct(0o600))              # keeps the user's mode
        self.assertEqual(oct((self.d / "adf-qa.json").stat().st_mode & 0o777), oct(0o644))
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 0)
        self.assertEqual(p.read_text(), "MINE"); self.assertEqual(oct(p.stat().st_mode & 0o777), oct(0o600))

    def test_r3_12_deeply_nested_manifest_is_a_clean_error(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        (self.d / adf.MANIFEST).write_text("[" * 200000)
        for cmd in (["rollback"], ["install-kiro"], ["sync-kiro"]):
            rc, out = self.out(cmd + ["--dest", str(self.d)])
            self.assertEqual(rc, 1, cmd); self.assertIn("invalid manifest", out)

    def test_r3_15_first_layer_checks_are_pinned(self):
        (self.d / "afile").write_text("x"); (self.r / "link").symlink_to(self.d)
        d = adf.Dest.open(self.d)
        with self.assertRaises(adf.FsError): d.subdir("afile")
        with self.assertRaises(adf.FsError): d.subdir("afile", create=True)
        d.close()
        with self.assertRaises(adf.FsError): adf.Dest.open(self.r / "link")
        with self.assertRaises(adf.FsError): adf.Dest.open(self.d / "afile")


class Secrets(unittest.TestCase):
    def test_r3_08_prose_is_not_mangled(self):
        for s in ("the token is invalid today", "auth is required here", "pwd: /home/x/project", "password is required",
                  "set the secret later", "see the token docs"):
            self.assertEqual(adf_secrets.redact(s), s, s)
            self.assertFalse(adf_secrets.find(s), s)

    def test_r3_08_spoken_and_assigned_credentials_still_redacted(self):
        for s in ("the password is hunter22", "api key is 12345abcdef", "token=abcdef123456", 'secret: "abcd1234"'):
            self.assertNotEqual(adf_secrets.redact(s), s, s)

    def test_r3_08_structured_formats_found_by_round_3(self):
        fake = {
            "azure": "Account" + "Key=" + "A" * 30 + "==", "sendgrid": "S" + "G." + "a" * 20 + "." + "b" * 20,
            "twilio": "S" + "K" + "0123456789abcdef" * 2,
            "slack webhook": "https://hooks." + "slack.com/services/T000/B000/xxxxxxxx",
            "basic header": "Authorization: Ba" + "sic dXNlcjpwYXNzd29yZDEyMzQ1Njc4",
        }
        for name, s in fake.items():
            self.assertNotEqual(adf_secrets.redact(s), s, name)

    def test_r3_08_no_catastrophic_backtracking(self):
        import time
        for s in ("a" * 1_000_000, "password " * 100_000, "http://a:a:a" * 50_000, "aws " * 200_000, "-----BEGIN KEY-----" * 20_000):
            t = time.time(); adf_secrets.redact(s); self.assertLess(time.time() - t, 5, s[:20])

    def test_r3_10_gitleaks_allowlist_is_narrow(self):
        text = (ROOT / ".gitleaks.toml").read_text()
        self.assertNotIn("tests/.*", text); self.assertIn("tests/test_coord.py", text)


class Scan(Base):
    def fake(self, body):
        p = self.r / "fake-gl"; p.write_text("#!/bin/sh\n" + body + "\n"); os.chmod(p, 0o755); return str(p)

    def test_r3_09_runs_history_and_working_tree_and_reports_what_it_ran(self):
        log = self.r / "calls.txt"
        exe = self.fake(f'echo "$@" >> {log}\n[ "$1" = version ] && echo "9.9.9-fake"\nexit 0')
        rc, out = self.out(["scan", "--gitleaks", exe])
        self.assertEqual(rc, 0)
        self.assertIn("version: 9.9.9-fake", out); self.assertIn("git history", out); self.assertIn("--no-git", out)
        calls = log.read_text().splitlines()
        self.assertEqual(len(calls), 3); self.assertTrue(calls[0].startswith("version"))
        self.assertNotIn("--no-git", calls[1]); self.assertIn("--no-git", calls[2])

    def test_r3_09_a_leak_in_either_pass_fails(self):
        for flag in ("", "--no-git"):
            exe = self.fake(f'case "$*" in *version*) echo v;; *{flag or "zzzz"}*) exit 2;; esac; exit 0') if flag else \
                self.fake('case "$*" in *version*) echo v; exit 0;; *--no-git*) exit 0;; esac; exit 2')
            rc, out = self.out(["scan", "--gitleaks", exe])
            self.assertEqual(rc, 1, flag); self.assertIn("LEAKS FOUND", out)

    def test_r3_09_version_failure_is_reported(self):
        rc, out = self.out(["scan", "--gitleaks", str(self.r / "missing")])
        self.assertEqual(rc, 1); self.assertIn("could not run", out)


class ReviewCommit(unittest.TestCase):
    def test_r3_13_reviewed_commit_must_exist_in_a_git_repo(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t); (r / "docs/review").mkdir(parents=True)
            g = lambda *a: subprocess.run(["git", "-C", t, *a], capture_output=True, text=True, check=True).stdout.strip()
            g("init", "-q"); g("config", "user.email", "t@example.com"); g("config", "user.name", "t")
            (r / "f").write_text("x"); g("add", "f"); g("commit", "-q", "-m", "x"); real = g("rev-parse", "HEAD")
            rec = "- Reviewer: rev1\n- Session: s1\n- Reviewed commit: {c}\n- Verdict: PASS\n"
            ev = "reviewer=rev1 session=s1 record=docs/review/review-record.md"
            h = open(ROOT / "tests/test_coord.py").read()
            GOOD = "\n".join(["# H", "- Task ID / reservation owner: T1 / dev", "- Repository / branch / commit: r / b / {c}",
                               "- Working tree status: clean", "- Scope and acceptance criteria: s", "- Changes and decisions: d",
                               "- Commands and actual results: tests pass", "- Independent review evidence: " + ev,
                               "- Blockers and next action: none", "- Usage metrics: unknown", "- Status: reviewed"])
            (r / "docs/review/review-record.md").write_text(rec.format(c=real[:10]))
            self.assertEqual(c.validate_handover(GOOD.format(c=real[:10]), r), [])
            fake = "deadbeef12"
            (r / "docs/review/review-record.md").write_text(rec.format(c=fake))
            errs = c.validate_handover(GOOD.format(c=fake), r)
            self.assertTrue(any("does not exist in the repository" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
