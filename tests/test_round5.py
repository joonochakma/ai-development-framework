"""Round-5 remediation: preflight integrity check and the write probe (M3). Temp directories only; nothing touches ~/.kiro."""
import contextlib, io, json, os, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import adf, adf_probe


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = adf.main(argv)
    return rc, out.getvalue()


class Preflight(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.r = Path(self.t.name)
        self.d = self.r / "agents"; self.d.mkdir(mode=0o700)
        (self.d / "kirocrew.json").write_text('{"name":"kirocrew"}')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 0)
        self.clean = mock.patch.object(adf, "_repo_clean", return_value=None)
        self.clean.start()

    def tearDown(self):
        self.clean.stop(); self.t.cleanup()

    def pf(self, *extra):
        return run(["preflight", "--dest", str(self.d), *extra])

    def test_clean_install_passes(self):
        rc, out = self.pf()
        self.assertEqual(rc, 0, out); self.assertIn("preflight: ok", out)

    def test_widened_spec_fails(self):
        p = self.d / "adf-reviewer.json"
        d = json.loads(p.read_text()); d["tools"].append("fs_write"); p.write_text(json.dumps(d))
        rc, out = self.pf()
        self.assertEqual(rc, 1); self.assertIn("adf-reviewer.json: differs from the repo spec", out)
        self.assertIn("does not match the manifest", out)

    def test_missing_and_replaced_specs_fail(self):
        (self.d / "adf-qa.json").unlink()
        (self.d / "adf-architect.json").unlink(); (self.d / "adf-architect.json").symlink_to(self.d / "kirocrew.json")
        rc, out = self.pf()
        self.assertEqual(rc, 1); self.assertIn("adf-qa.json: missing", out); self.assertIn("adf-architect.json: symlink", out)

    def test_extra_adf_spec_fails(self):
        (self.d / "adf-evil.json").write_text('{"name":"adf-evil","prompt":"x","tools":["*"]}')
        rc, out = self.pf()
        self.assertEqual(rc, 1); self.assertIn("adf-evil.json: unexpected adf-* spec", out)

    def test_group_or_world_writable_fails(self):
        os.chmod(self.d / "adf-qa.json", 0o666)
        rc, out = self.pf()
        self.assertEqual(rc, 1); self.assertIn("adf-qa.json: group/world-writable", out)
        os.chmod(self.d / "adf-qa.json", 0o644); os.chmod(self.d, 0o777)
        try:
            rc, out = self.pf()
            self.assertEqual(rc, 1); self.assertIn("is group/world-writable", out)
        finally:
            os.chmod(self.d, 0o700)

    def test_symlinked_or_missing_destination_is_refused(self):
        link = self.r / "link"; link.symlink_to(self.d)
        self.assertEqual(run(["preflight", "--dest", str(link)])[0], 2)
        rc, out = run(["preflight", "--dest", str(self.r / "nope")])
        self.assertEqual(rc, 1); self.assertIn("does not exist", out)

    def test_dirty_repo_fails(self):
        with mock.patch.object(adf, "_repo_clean", return_value="uncommitted changes in agents/specs or scripts"):
            rc, out = self.pf()
        self.assertEqual(rc, 1); self.assertIn("repo: uncommitted changes", out)

    def test_baseline_detects_changes_to_other_agents(self):
        base = self.r / "baseline.json"
        rc, out = self.pf("--write-baseline", str(base))
        self.assertEqual(rc, 0, out); self.assertTrue(base.is_file())
        self.assertEqual(self.pf("--baseline", str(base))[0], 0)
        (self.d / "kirocrew.json").write_text('{"name":"kirocrew","tools":["*"]}')
        (self.d / "planted.json").write_text("{}")
        rc, out = self.pf("--baseline", str(base))
        self.assertEqual(rc, 1)
        self.assertIn("baseline: kirocrew.json changed", out); self.assertIn("baseline: planted.json added", out)

    def test_bad_baseline_file_fails(self):
        bad = self.r / "bad.json"; bad.write_text("[1]")
        rc, out = self.pf("--baseline", str(bad))
        self.assertEqual(rc, 1); self.assertIn("unreadable", out)

    def test_preflight_writes_nothing_into_the_destination(self):
        before = {p.name: p.read_bytes() for p in self.d.iterdir() if p.is_file()}
        self.pf(); self.pf("--write-baseline", str(self.r / "b.json"))
        self.assertEqual({p.name: p.read_bytes() for p in self.d.iterdir() if p.is_file()}, before)

    def test_failed_check_fails_preflight(self):
        with mock.patch.object(adf, "check", return_value=["adf-qa.json: boom"]):
            rc, out = self.pf()
        self.assertEqual(rc, 1); self.assertIn("check: adf-qa.json: boom", out)


class RepoClean(unittest.TestCase):
    def test_reports_git_output(self):
        with mock.patch.object(adf.subprocess, "run") as r:
            r.return_value = adf.subprocess.CompletedProcess([], 0, " M agents/specs/adf-qa.json\n", "")
            self.assertIn("adf-qa.json", adf._repo_clean())
            r.return_value = adf.subprocess.CompletedProcess([], 0, "", "")
            self.assertIsNone(adf._repo_clean())
            r.return_value = adf.subprocess.CompletedProcess([], 128, "", "not a repo")
            self.assertIn("git status failed", adf._repo_clean())


class WriteProbe(unittest.TestCase):
    def test_writable_dir_is_reported_and_left_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "keep.json").write_text("x")
            rc, msg = adf_probe.probe(d)
            self.assertEqual(rc, 1); self.assertIn("WRITABLE", msg); self.assertIn("removed again", msg)
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()), ["keep.json"])
            self.assertEqual((Path(d) / "keep.json").read_text(), "x")

    def test_read_only_dir_is_reported_blocked(self):
        if os.geteuid() == 0:
            self.skipTest("root ignores directory permissions")
        with tempfile.TemporaryDirectory() as d:
            os.chmod(d, 0o500)
            try:
                rc, msg = adf_probe.probe(d)
            finally:
                os.chmod(d, 0o700)
            self.assertEqual(rc, 0); self.assertIn("BLOCKED", msg)

    def test_symlink_and_missing_dirs_are_not_probed(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "link").symlink_to(d)
            self.assertEqual(adf_probe.probe(Path(d) / "link")[0], 2)
            self.assertEqual(adf_probe.probe(Path(d) / "missing")[0], 2)

    def test_requires_explicit_confirmation(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(adf_probe.main(["--dir", d]), 2)
            self.assertEqual(list(Path(d).iterdir()), [])
            self.assertEqual(adf_probe.main(["--dir", d, "--yes"]), 1)
            self.assertEqual(list(Path(d).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
