"""Regression tests for the round-2 review findings N1-N4, N9 and the Gitleaks scan wrapper.
All filesystem work happens in temporary directories; nothing touches ~/.kiro."""
import fcntl, json, os, shutil, stat, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import adf

ADF = str(ROOT / "scripts" / "adf.py")
NAMES = sorted(f.name for f in adf.spec_files())


def run(*args):
    return subprocess.run([sys.executable, ADF, *args], capture_output=True, text=True)


def manifest(d):
    return json.loads((Path(d) / adf.MANIFEST).read_text())


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.r = Path(self.t.name)
        self.d = self.r / "agents"; self.d.mkdir()

    def tearDown(self): self.t.cleanup()

    def snap(self):
        return {str(p.relative_to(self.d)): p.read_bytes() for p in self.d.rglob("*") if p.is_file()}


class Concurrency(Base):
    def test_n1_parallel_installs_leave_one_valid_manifest(self):
        for i in range(4):  # the race is probabilistic: repeat on fresh destinations (old code failed within 1-3 rounds)
            self.d = self.r / f"agents{i}"  # absent: installers race to create it
            self._parallel()

    def _parallel(self):
        procs = [subprocess.Popen([sys.executable, ADF, "install-kiro", "--dest", str(self.d)], stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True) for _ in range(16)]
        outs = [(p.wait(), p.stdout.read()) for p in procs]
        self.assertEqual([rc for rc, _ in outs], [0] * 16, outs)
        m = manifest(self.d)
        self.assertEqual(len(m["history"]), 1)                                   # only one process changed anything
        self.assertEqual(sorted(m["installed"]), NAMES)
        self.assertEqual(sorted(p.name for p in self.d.glob("adf-*.json")), NAMES)
        self.assertEqual([p.name for p in self.d.glob(".*adf-tmp")], [])         # no stray temp files
        self.assertEqual(adf.main(["status", "--dest", str(self.d)]), 0)
        self.assertEqual(run("rollback", "--dest", str(self.d)).returncode, 0)
        self.assertEqual(list(self.d.glob("adf-*.json")), [])

    def test_n1_parallel_forced_installs_keep_the_original_in_one_hashed_backup(self):
        (self.d / "adf-qa.json").write_text("MINE")
        procs = [subprocess.Popen([sys.executable, ADF, "install-kiro", "--dest", str(self.d), "--force"],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for _ in range(8)]
        self.assertEqual([p.wait() for p in procs], [0] * 8)
        m = manifest(self.d)
        self.assertEqual(len(m["history"]), 1)
        e = m["history"][0]
        self.assertEqual(e["backed_up"], ["adf-qa.json"])
        self.assertEqual((self.d / adf.BACKUPS / e["stamp"] / "adf-qa.json").read_text(), "MINE")
        self.assertEqual(run("rollback", "--dest", str(self.d)).returncode, 0)
        self.assertEqual((self.d / "adf-qa.json").read_text(), "MINE")

    def test_n1_lock_is_held_across_processes_and_times_out_cleanly(self):
        fd = os.open(self.d, os.O_RDONLY | os.O_DIRECTORY)
        fcntl.flock(fd, fcntl.LOCK_EX)
        try:
            with mock.patch.object(adf, "LOCK_TIMEOUT", 0.3):
                self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 1)
                self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)
                self.assertEqual(adf.main(["install-codex", "--target", str(self.d)]), 1)
            self.assertEqual(list(self.d.glob("adf-*.json")), [])
        finally:
            os.close(fd)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 0)

    def test_n9_parallel_codex_installs_preserve_the_original(self):
        t = self.r / "proj"; t.mkdir(); (t / "AGENTS.md").write_text("ORIGINAL")
        procs = [subprocess.Popen([sys.executable, ADF, "install-codex", "--target", str(t), "--force"],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for _ in range(6)]
        self.assertEqual([p.wait() for p in procs], [0] * 6)
        self.assertTrue((t / "AGENTS.md").read_text().startswith(adf.GENERATED_MARK))
        self.assertEqual([p.read_text() for p in t.glob("AGENTS.md.bak-*")], ["ORIGINAL"])  # lock: only one backup


class Adversarial(Base):
    def test_n2_planted_temp_symlink_is_ignored(self):
        victim = self.r / "victim.txt"; victim.write_text("keep")
        for n in NAMES + [adf.MANIFEST]:
            (self.d / f".{n}.adf-tmp").symlink_to(victim)                        # the old predictable names
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 0)
        self.assertEqual(victim.read_text(), "keep")

    def test_n2_temp_names_are_unique_and_exclusive(self):
        d = adf.Dest.open(self.d)
        victim = self.r / "victim.txt"; victim.write_text("keep")
        with mock.patch.object(adf.secrets, "token_hex", return_value="fixed"):
            (self.d / f".x.json.{os.getpid()}.fixed.adf-tmp").symlink_to(victim)  # even a guessed name is not followed
            with self.assertRaises(FileExistsError):
                d.write_atomic("x.json", b"new")
        self.assertEqual(victim.read_text(), "keep"); d.close()

    def test_n3_backup_dir_symlink_is_refused(self):
        outside = self.r / "outside"; outside.mkdir()
        (self.d / "adf-qa.json").write_text("MINE")
        (self.d / adf.BACKUPS).symlink_to(outside)
        before = self.snap()
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--force"]), 2)
        self.assertEqual(list(outside.iterdir()), [])                            # nothing written outside
        self.assertEqual(self.snap(), before)                                    # install undone
        self.assertEqual((self.d / "adf-qa.json").read_text(), "MINE")

    def test_n3_backup_dir_is_a_file_and_manifest_symlink(self):
        (self.d / "adf-qa.json").write_text("MINE"); (self.d / adf.BACKUPS).write_text("x")
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--force"]), 2)
        (self.d / adf.BACKUPS).unlink()
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--force"]), 0)
        real = self.r / "real-manifest"; shutil.move(str(self.d / adf.MANIFEST), real)
        (self.d / adf.MANIFEST).symlink_to(real)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--force"]), 1)

    def test_n3_stamp_dir_symlink_makes_rollback_fail_safely(self):
        (self.d / "adf-qa.json").write_text("MINE")
        adf.main(["install-kiro", "--dest", str(self.d), "--force"])
        stamp = manifest(self.d)["history"][-1]["stamp"]
        bd = self.d / adf.BACKUPS / stamp; moved = self.r / "moved"; shutil.move(str(bd), moved); bd.symlink_to(moved)
        before = self.snap()
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 2)
        self.assertEqual(self.snap(), before)

    def test_n4_backup_hash_mismatch_blocks_rollback(self):
        (self.d / "adf-qa.json").write_text("MINE")
        adf.main(["install-kiro", "--dest", str(self.d), "--force"])
        e = manifest(self.d)["history"][-1]
        (self.d / adf.BACKUPS / e["stamp"] / "adf-qa.json").write_text("INJECTED")
        before = self.snap()
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d), "--force"]), 1)  # force does not skip integrity
        self.assertEqual(self.snap(), before)

    def test_n4_rollback_keeps_edits_to_backed_up_files(self):
        (self.d / "adf-qa.json").write_text("MINE")
        adf.main(["install-kiro", "--dest", str(self.d), "--force"])
        (self.d / "adf-qa.json").write_text("EDITED AFTER INSTALL")
        before = self.snap()
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 2)
        self.assertEqual(self.snap(), before)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d), "--dry-run"]), 2)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d), "--force"]), 0)
        self.assertEqual((self.d / "adf-qa.json").read_text(), "MINE")
        saved = list((self.d / adf.BACKUPS).glob("rb-*/adf-qa.json"))             # the user's edit is not lost
        self.assertEqual([p.read_text() for p in saved], ["EDITED AFTER INSTALL"])

    def test_n4_force_rollback_saves_edited_created_files_too(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        (self.d / "adf-reviewer.json").write_text("EDIT")
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d), "--force"]), 0)
        self.assertEqual([p.read_text() for p in (self.d / adf.BACKUPS).glob("rb-*/adf-reviewer.json")], ["EDIT"])
        self.assertEqual(list(self.d.glob("adf-*.json")), [])

    def test_n4_rollback_restores_previous_install_hash(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        before = manifest(self.d)["installed"]["adf-qa.json"]
        orig = adf.SPECS
        with tempfile.TemporaryDirectory() as s:
            for f in orig.glob("adf-*.json"):
                (Path(s) / f.name).write_bytes(f.read_bytes())
            (Path(s) / "adf-qa.json").write_text(json.dumps({**json.loads((orig / "adf-qa.json").read_text()), "description": "v2"}))
            with mock.patch.object(adf, "SPECS", Path(s)):
                self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 0)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 0)
        self.assertEqual(manifest(self.d)["installed"]["adf-qa.json"], before)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 0)   # no spurious conflict afterwards

    def test_n4_rollback_refuses_symlinked_dest_and_symlinked_targets(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        link = self.r / "link"; link.symlink_to(self.d)
        self.assertEqual(adf.main(["rollback", "--dest", str(link)]), 2)
        self.assertEqual(len(list(self.d.glob("adf-*.json"))), 8)
        victim = self.r / "victim.txt"; victim.write_text("keep")
        (self.d / "adf-qa.json").unlink(); (self.d / "adf-qa.json").symlink_to(victim)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d), "--force"]), 2)
        self.assertEqual(victim.read_text(), "keep")

    def test_n4_manifest_hash_fields_are_validated(self):
        (self.d / "adf-qa.json").write_text("MINE")
        adf.main(["install-kiro", "--dest", str(self.d), "--force"])
        good = manifest(self.d)
        for mut in (lambda m: m["history"][-1].pop("backup_hashes"),
                    lambda m: m["history"][-1]["backup_hashes"].update({"adf-qa.json": "zz"}),
                    lambda m: m["history"][-1]["backup_hashes"].update({"adf-other.json": "0" * 64}),
                    lambda m: m["history"][-1]["wrote"].update({"adf-zzz.json": "0" * 64}),
                    lambda m: m["installed"].update({"adf-qa.json": "nothex"})):
            m = json.loads(json.dumps(good)); mut(m); (self.d / adf.MANIFEST).write_text(json.dumps(m))
            self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)

    def test_n4_failed_rollback_is_undone(self):
        (self.d / "adf-qa.json").write_text("MINE")
        adf.main(["install-kiro", "--dest", str(self.d), "--force"])
        before = self.snap()
        real = adf.Dest.write_atomic; calls = {"n": 0}

        def flaky(self_, name, data, mode=0o644):
            calls["n"] += 1
            if name == adf.MANIFEST:
                raise OSError("disk full")
            return real(self_, name, data, mode)
        with mock.patch.object(adf.Dest, "write_atomic", flaky):
            self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)
        self.assertEqual(self.snap(), before)

    def test_destination_types_are_handled_without_tracebacks(self):
        f = self.r / "afile"; f.write_text("x")
        for cmd in (["install-kiro"], ["sync-kiro"], ["rollback"], ["status"]):
            r = run(*cmd, "--dest", str(f))
            self.assertIn(r.returncode, (1, 2), cmd); self.assertNotIn("Traceback", r.stdout + r.stderr, cmd)
        r = run("install-codex", "--target", str(f)); self.assertEqual(r.returncode, 2); self.assertNotIn("Traceback", r.stderr)
        ro = self.r / "ro"; ro.mkdir(); os.chmod(ro, 0o555)
        try:
            r = run("install-kiro", "--dest", str(ro / "new" / "agents"))
            self.assertEqual(r.returncode, 1); self.assertNotIn("Traceback", r.stderr)
            r = run("install-codex", "--target", str(ro / "new")); self.assertEqual(r.returncode, 1); self.assertNotIn("Traceback", r.stderr)
        finally:
            os.chmod(ro, 0o755)
        r = run("rollback", "--dest", str(self.r / "missing")); self.assertEqual(r.returncode, 1); self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(run("status", "--dest", str(self.r / "missing")).returncode, 1)

    def test_special_files_at_spec_names_are_blocked_not_opened(self):
        os.mkfifo(self.d / "adf-qa.json")                                        # opening this for read would hang
        (self.d / "adf-architect.json").mkdir()
        for extra in ([], ["--force"]):
            r = subprocess.run([sys.executable, ADF, "install-kiro", "--dest", str(self.d), *extra], capture_output=True, text=True, timeout=20)
            self.assertEqual(r.returncode, 2, r.stdout)
        self.assertTrue(stat.S_ISFIFO(os.lstat(self.d / "adf-qa.json").st_mode))
        self.assertEqual(run("status", "--dest", str(self.d)).returncode, 1)

    def test_foreign_special_file_never_pruned(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        os.mkfifo(self.d / "adf-zzz.json")
        r = subprocess.run([sys.executable, ADF, "sync-kiro", "--dest", str(self.d), "--force"], capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, 0); self.assertTrue((self.d / "adf-zzz.json").exists())

    def test_dry_run_creates_nothing_even_for_missing_dest(self):
        for args in (["install-kiro"], ["sync-kiro"]):
            self.assertEqual(adf.main(args + ["--dest", str(self.r / "nope"), "--dry-run"]), 0)
        self.assertFalse((self.r / "nope").exists())
        self.assertEqual(adf.main(["install-codex", "--target", str(self.r / "nope2"), "--dry-run"]), 0)
        self.assertFalse((self.r / "nope2").exists())


class Codex(Base):
    def test_n9_agents_md_directory_and_special_files(self):
        t = self.r / "proj"; t.mkdir(); (t / "AGENTS.md").mkdir()
        r = run("install-codex", "--target", str(t))
        self.assertEqual(r.returncode, 2); self.assertNotIn("Traceback", r.stdout + r.stderr)
        self.assertEqual(run("install-codex", "--target", str(t), "--force").returncode, 2)
        (t / "AGENTS.md").rmdir(); os.mkfifo(t / "AGENTS.md")
        r = subprocess.run([sys.executable, ADF, "install-codex", "--target", str(t)], capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, 2)
        (t / "AGENTS.md").unlink(); (t / "AGENTS.md").symlink_to(self.r / "nonexistent")
        self.assertEqual(run("install-codex", "--target", str(t), "--force").returncode, 2)
        link = self.r / "linkproj"; link.symlink_to(t)
        self.assertEqual(run("install-codex", "--target", str(link)).returncode, 2)

    def test_n9_generated_file_contains_full_role_prompts(self):
        t = self.r / "proj"; t.mkdir()
        self.assertEqual(adf.main(["install-codex", "--target", str(t)]), 0)
        text = (t / "AGENTS.md").read_text()
        for f in adf.spec_files():
            d = json.loads(f.read_text())
            self.assertIn(f"### {d['name']}", text); self.assertIn(d["prompt"].rstrip(), text, d["name"])
        self.assertIn("does not enforce", text)

    def test_existing_agents_md_survives_every_path(self):
        t = self.r / "proj"; t.mkdir(); p = t / "AGENTS.md"; p.write_text("MINE")
        for args in ([], ["--dry-run"], ["--dry-run", "--force"]):
            adf.main(["install-codex", "--target", str(t), *args])
            self.assertEqual(p.read_text(), "MINE")
        self.assertEqual(adf.main(["install-codex", "--target", str(t), "--output", "AGENTS.adf.md"]), 0)
        self.assertEqual(p.read_text(), "MINE")
        p.write_text(adf.GENERATED_MARK + "\nhand written after the marker\n")
        self.assertEqual(adf.main(["install-codex", "--target", str(t)]), 0)      # looks generated: replaced, but backed up
        self.assertIn("hand written", next(t.glob("AGENTS.md.bak-*")).read_text())
        for bad in ("../x", ".hidden", "a/b", "", "a b", "x" * 200):
            self.assertEqual(adf.main(["install-codex", "--target", str(t), "--output", bad]), 1, bad)


class Scan(Base):
    def fake(self, code, text=""):
        p = self.r / f"fake-gitleaks-{code}"; p.write_text(f"#!/bin/sh\necho '{text}'\nexit {code}\n"); os.chmod(p, 0o755)
        return str(p)

    def test_not_installed_is_reported_not_silently_passed(self):
        with mock.patch.object(adf.shutil, "which", return_value=None), mock.patch.object(adf.subprocess, "run") as sr:
            self.assertEqual(adf.main(["scan"]), 3)
            sr.assert_not_called()                                              # nothing is installed or executed

    def test_exit_code_mapping(self):
        self.assertEqual(adf.main(["scan", "--gitleaks", self.fake(0)]), 0)
        self.assertEqual(adf.main(["scan", "--gitleaks", self.fake(2, "finding")]), 1)
        self.assertEqual(adf.main(["scan", "--gitleaks", self.fake(126)]), 1)
        self.assertEqual(adf.main(["scan", "--gitleaks", str(self.r / "missing")]), 1)

    def test_command_line_and_config(self):
        with mock.patch.object(adf.subprocess, "run") as sr:
            sr.return_value = subprocess.CompletedProcess([], 0, "v", "")
            adf.scan("/x/gitleaks")
        cmds = [c.args[0] for c in sr.call_args_list]
        self.assertEqual(cmds[0], ["/x/gitleaks", "version"])
        for cmd in cmds[1:]:
            self.assertEqual(cmd[:2], ["/x/gitleaks", "detect"]); self.assertIn("--redact", cmd); self.assertIn("--exit-code", cmd)
            self.assertIn("--config", cmd)
        self.assertTrue((ROOT / ".gitleaks.toml").is_file())

    def test_check_survives_malformed_specs(self):
        with tempfile.TemporaryDirectory() as s:
            for f in adf.SPECS.glob("adf-*.json"):
                (Path(s) / f.name).write_bytes(f.read_bytes())
            (Path(s) / "adf-qa.json").write_text(json.dumps({"name": "adf-qa", "prompt": "p", "tools": [{"a": 1}]}))
            (Path(s) / "adf-devops.json").write_text("[]")
            with mock.patch.object(adf, "SPECS", Path(s)):
                errs = adf.check()
        self.assertTrue(any("adf-qa.json" in e for e in errs)); self.assertTrue(any("adf-devops.json" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
