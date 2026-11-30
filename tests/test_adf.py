import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import adf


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
                if p.name in ("adf.py", "adf_coord.py", "test_adf.py", "test_coord.py"):
                    continue
                for m in adf.SECRET_MARKERS:
                    self.assertNotIn(m, p.read_text(), str(p))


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
        self.assertEqual(adf.main(["sync-kiro", "--dest", str(self.d)]), 2)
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
