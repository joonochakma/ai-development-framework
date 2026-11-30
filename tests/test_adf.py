import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import adf, adf_secrets


def tree(d):
    return {str(p.relative_to(d)): p.read_bytes() for p in Path(d).rglob("*") if p.is_file() and adf.BACKUPS not in p.parts}


class Specs(unittest.TestCase):
    def test_check_clean(self):
        self.assertEqual(adf.check(), [])

    def test_one_spec_per_role(self):
        roles = (ROOT / "agents/roles.md").read_text().count("\n- ")
        self.assertEqual(len(adf.spec_files()), roles)

    def test_read_only_roles_have_no_effective_write(self):
        seen = set()
        for f in adf.spec_files():
            d = json.loads(f.read_text())
            if d["name"] in adf.READ_ONLY_ROLES:
                seen.add(d["name"])
                self.assertEqual(adf.effective_capabilities(d), set(), d["name"])
                self.assertLessEqual(set(d["tools"]), adf.READ_TOOLS)
        self.assertEqual(seen, adf.READ_ONLY_ROLES)

    def test_capability_detection(self):
        for spec in ({"tools": ["execute_bash"]}, {"tools": ["@github"]}, {"tools": ["*"]},
                     {"tools": [], "mcpServers": {"x": {}}}, {"tools": [], "includeMcpJson": True}):
            self.assertTrue(adf.effective_capabilities(spec), spec)
        self.assertEqual(adf.effective_capabilities({"tools": ["fs_read", "grep"]}), set())

    def test_allowed_tools_subset(self):
        for f in adf.spec_files():
            d = json.loads(f.read_text())
            self.assertLessEqual(set(d["allowedTools"]), set(d["tools"]))

    def test_no_secrets_in_repo(self):
        for p in ROOT.rglob("*"):
            if p.is_file() and ".git" not in p.parts and p.suffix in (".md", ".json", ".py"):
                if p.name in ("adf.py", "adf_coord.py", "adf_secrets.py", "test_adf.py", "test_coord.py", "test_round3.py"):
                    continue
                for m in adf.SECRET_MARKERS:
                    self.assertNotIn(m, p.read_text(), str(p))
                self.assertFalse(adf_secrets.find(p.read_text()), f"{p}: matches a redaction pattern")


class Install(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = Path(self.t.name) / "agents"
        self.d.mkdir()
        (self.d / "other.json").write_text('{"keep":1}')
        (self.d / "kirocrew.json").write_text('{"keep":2}')

    def tearDown(self):
        self.t.cleanup()

    def test_dry_run_writes_nothing(self):
        before = tree(self.d)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--dry-run"]), 0)
        self.assertEqual(tree(self.d), before)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d / "nonexistent"), "--dry-run"]), 0)
        self.assertFalse((self.d / "nonexistent").exists())

    def test_install_idempotent_and_preserves_foreign(self):
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 0)
        first = tree(self.d)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 0)
        self.assertEqual(tree(self.d), first)
        self.assertEqual((self.d / "other.json").read_text(), '{"keep":1}')
        self.assertEqual((self.d / "kirocrew.json").read_text(), '{"keep":2}')
        self.assertEqual(adf.main(["status", "--dest", str(self.d)]), 0)
        self.assertEqual(len(_m(self.d)["history"]), 1)  # second run changed nothing

    def test_conflict_with_preexisting_file_blocks(self):
        (self.d / "adf-qa.json").write_text('{"mine":true}')
        before = tree(self.d)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 2)
        self.assertEqual(tree(self.d), before)

    def test_conflict_with_local_edit_after_install(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        (self.d / "adf-qa.json").write_text('{"edited":true}')
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 2)
        self.assertEqual((self.d / "adf-qa.json").read_text(), '{"edited":true}')

    def test_force_backs_up_then_rollback_restores(self):
        (self.d / "adf-qa.json").write_text('{"mine":true}')
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--force"]), 0)
        self.assertNotEqual((self.d / "adf-qa.json").read_text(), '{"mine":true}')
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 0)
        self.assertEqual((self.d / "adf-qa.json").read_text(), '{"mine":true}')
        self.assertEqual([p.name for p in self.d.glob("adf-*.json")], ["adf-qa.json"])
        self.assertEqual((self.d / "other.json").read_text(), '{"keep":1}')

    def test_rollback_dry_run_and_empty(self):
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)
        adf.main(["install-kiro", "--dest", str(self.d)])
        before = tree(self.d)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d), "--dry-run"]), 0)
        self.assertEqual(tree(self.d), before)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 0)
        self.assertEqual(list(self.d.glob("adf-*.json")), [])

    def test_sync_prunes_only_own_stale(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        (self.d / "adf-stale.json").write_text("{}")  # foreign, not in manifest
        self.assertEqual(adf.main(["sync-kiro", "--dest", str(self.d)]), 0)  # foreign file reported, not pruned
        self.assertTrue((self.d / "adf-stale.json").exists())
        self.assertEqual(adf.main(["sync-kiro", "--dest", str(self.d), "--force"]), 0)  # --force never prunes foreign
        self.assertTrue((self.d / "adf-stale.json").exists())
        m = _m(self.d); m["installed"]["adf-old.json"] = adf.sha(b"{}")
        (self.d / MANI).write_text(json.dumps(m)); (self.d / "adf-old.json").write_text("{}")
        (self.d / "adf-stale.json").unlink()
        self.assertEqual(adf.main(["sync-kiro", "--dest", str(self.d)]), 0)
        self.assertFalse((self.d / "adf-old.json").exists())

    def test_update_after_unmodified_install_is_not_conflict(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        orig = adf.SPECS
        with tempfile.TemporaryDirectory() as s:
            for f in orig.glob("adf-*.json"):
                (Path(s) / f.name).write_bytes(f.read_bytes())
            (Path(s) / "adf-qa.json").write_text(json.dumps({**json.loads((orig / "adf-qa.json").read_text()), "description": "new"}))
            adf.SPECS = Path(s)
            try:
                self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 0)
            finally:
                adf.SPECS = orig
        self.assertIn("new", (self.d / "adf-qa.json").read_text())


MANI = adf.MANIFEST


def _m(d):
    return json.loads((Path(d) / MANI).read_text())


class Hardening(unittest.TestCase):
    """Regression tests for findings F1-F8 of the separate-session review (commit ed12b06)."""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.r = Path(self.t.name)
        self.d = self.r / "w" / "agents"; self.d.mkdir(parents=True)

    def tearDown(self): self.t.cleanup()

    def _man(self, fn):
        m = _m(self.d); fn(m); (self.d / MANI).write_text(json.dumps(m))

    def test_f1_tampered_manifest_cannot_escape(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        victim = self.r / "w" / "important.txt"; victim.write_text("keep")
        self._man(lambda m: m["history"][-1].update(created=["../important.txt"]))
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)
        self.assertEqual(victim.read_text(), "keep")
        for bad in (["/etc/x.json"], ["a/b.json"], ["adf-x.json/../../y"]):
            self._man(lambda m: m["history"][-1].update(created=bad))
            self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)
        self._man(lambda m: m["history"][-1].update(created=[], stamp="../../x"))
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)

    def test_f1_corrupt_manifest_is_clean_error(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        (self.d / MANI).write_text("{nope")
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)]), 1)

    def test_f2_symlinks_never_followed(self):
        out = self.r / "outside.json"
        (self.d / "adf-architect.json").symlink_to(out)  # dangling
        for extra in ([], ["--force"]):
            self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d)] + extra), 2)
        self.assertFalse(out.exists())
        victim = self.r / "victim.txt"; victim.write_text("keep")
        (self.d / "adf-architect.json").unlink(); (self.d / "adf-qa.json").symlink_to(victim)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--force"]), 2)
        self.assertEqual(victim.read_text(), "keep")
        link = self.r / "linkdest"; link.symlink_to(self.d)
        self.assertEqual(adf.main(["install-kiro", "--dest", str(link)]), 2)

    def test_f4_force_sync_with_foreign_adf_file(self):
        (self.d / "adf-custom.json").write_text("{}")
        self.assertEqual(adf.main(["sync-kiro", "--dest", str(self.d), "--force"]), 0)
        self.assertEqual((self.d / "adf-custom.json").read_text(), "{}")

    def test_f5_failed_install_is_undone(self):
        import os
        (self.d / "adf-qa.json").write_text("mine"); os.chmod(self.d / "adf-qa.json", 0o444)
        os.chmod(self.d, 0o555)
        try:
            self.assertEqual(adf.main(["install-kiro", "--dest", str(self.d), "--force"]), 1)
        finally:
            os.chmod(self.d, 0o755)
        self.assertEqual([p.name for p in self.d.glob("adf-*.json")], ["adf-qa.json"])
        self.assertEqual((self.d / "adf-qa.json").read_text(), "mine")

    def test_f5_rollback_with_missing_backup_changes_nothing(self):
        import shutil
        (self.d / "adf-qa.json").write_text("mine")
        adf.main(["install-kiro", "--dest", str(self.d), "--force"])
        shutil.rmtree(self.d / adf.BACKUPS)
        before = tree(self.d)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 1)
        self.assertEqual(tree(self.d), before)
        self.assertEqual(len(_m(self.d)["history"]), 1)

    def test_f5_multi_step_rollback(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        (self.d / "adf-qa.json").unlink(); (self.d / MANI).write_text(json.dumps(
            {**_m(self.d), "installed": {k: v for k, v in _m(self.d)["installed"].items() if k != "adf-qa.json"}}))
        adf.main(["install-kiro", "--dest", str(self.d)])
        self.assertEqual(len(_m(self.d)["history"]), 2)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 0)
        self.assertEqual(len(list(self.d.glob("adf-*.json"))), 7)
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 0)
        self.assertEqual(list(self.d.glob("adf-*.json")), [])

    def test_f6_rollback_keeps_user_edits(self):
        adf.main(["install-kiro", "--dest", str(self.d)])
        (self.d / "adf-qa.json").write_text("edited")
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d)]), 2)
        self.assertEqual((self.d / "adf-qa.json").read_text(), "edited")
        self.assertEqual(adf.main(["rollback", "--dest", str(self.d), "--force"]), 0)

    def test_f7_codex_symlink_and_backup_clobber(self):
        t = self.r / "proj"; t.mkdir()
        out = self.r / "outside.md"
        (t / "AGENTS.md").symlink_to(out)
        self.assertEqual(adf.main(["install-codex", "--target", str(t)]), 2)
        self.assertEqual(adf.main(["install-codex", "--target", str(t), "--force"]), 2)
        self.assertFalse(out.exists())
        (t / "AGENTS.md").unlink()
        (t / "AGENTS.md").write_text("A")
        adf.main(["install-codex", "--target", str(t), "--force"])
        (t / "AGENTS.md").write_text("B")
        adf.main(["install-codex", "--target", str(t), "--force"])
        self.assertEqual(sorted(p.read_text() for p in t.glob("AGENTS.md.bak-*")), ["A", "B"])

    def test_f8_allowlist_rejects_unknown_tools(self):
        for tool in ("use_aws", "delegate", "subagent", "FS_WRITE", "fs_write ", "builtin/fs_write", "knowledge"):
            self.assertTrue(adf.effective_capabilities({"tools": ["fs_read", tool]}), tool)
            self.assertTrue(adf.effective_capabilities({"tools": ["fs_read"], "allowedTools": [tool]}), tool)


class Codex(unittest.TestCase):
    def test_new_and_idempotent(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(adf.main(["install-codex", "--target", t]), 0)
            s = (Path(t) / "AGENTS.md").read_text()
            self.assertIn("Never auto-merge", s); self.assertIn("adf-qa", s)
            self.assertEqual(adf.main(["install-codex", "--target", t]), 0)
            self.assertEqual((Path(t) / "AGENTS.md").read_text(), s)
            self.assertEqual([p.name for p in Path(t).iterdir()], ["AGENTS.md"])

    def test_never_overwrites_existing_agents_md(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "AGENTS.md"; p.write_text("mine")
            self.assertEqual(adf.main(["install-codex", "--target", t]), 2)
            self.assertEqual(p.read_text(), "mine")
            self.assertEqual(adf.main(["install-codex", "--target", t, "--output", "AGENTS.adf.md"]), 0)
            self.assertEqual(p.read_text(), "mine")
            self.assertEqual(adf.main(["install-codex", "--target", t, "--output", "../x.md"]), 1)

    def test_force_backs_up(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "AGENTS.md"; p.write_text("mine")
            self.assertEqual(adf.main(["install-codex", "--target", t, "--force"]), 0)
            baks = list(Path(t).glob("AGENTS.md.bak-*"))
            self.assertEqual(len(baks), 1); self.assertEqual(baks[0].read_text(), "mine")

    def test_dry_run(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(adf.main(["install-codex", "--target", t, "--dry-run"]), 0)
            self.assertEqual(list(Path(t).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
