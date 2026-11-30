import json, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import adf


class T(unittest.TestCase):
    def test_check_clean(self):
        self.assertEqual(adf.check(), [])

    def test_one_spec_per_role(self):
        roles = (ROOT / "agents/roles.md").read_text().lower().count("\n- ")
        self.assertEqual(len(adf.spec_files()), roles)

    def test_specs_only_known_fields_and_no_write_for_reviewers(self):
        for f in adf.spec_files():
            d = json.loads(f.read_text())
            self.assertLessEqual(set(d), adf.ALLOWED)
            if d["name"] in ("adf-reviewer", "adf-architect", "adf-product-analyst"):
                self.assertNotIn("fs_write", d["tools"])

    def test_install_sync_status_and_scope(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "other.json").write_text("{}")
            (d / "adf-stale.json").write_text("{}")
            self.assertEqual(adf.main(["install-kiro", "--dest", t]), 0)
            self.assertTrue((d / "adf-stale.json").exists())
            self.assertEqual(adf.main(["status", "--dest", t]), 0)
            (d / "adf-developer.json").write_text("{}")
            self.assertEqual(adf.main(["status", "--dest", t]), 1)
            self.assertEqual(adf.main(["sync-kiro", "--dest", t]), 0)
            self.assertFalse((d / "adf-stale.json").exists())
            self.assertTrue((d / "other.json").exists())
            self.assertEqual(adf.main(["status", "--dest", t]), 0)

    def test_codex_output(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(adf.main(["install-codex", "--target", t]), 0)
            s = (Path(t) / "AGENTS.md").read_text()
            self.assertIn("Never auto-merge", s)
            self.assertIn("adf-qa", s)

    def test_no_secrets_in_repo(self):
        for p in ROOT.rglob("*"):
            if p.is_file() and ".git" not in p.parts and p.suffix in (".md", ".json", ".py"):
                if p.name == "adf.py":
                    continue
                txt = p.read_text()
                for m in adf.SECRET_MARKERS:
                    self.assertNotIn(m, txt, str(p))


if __name__ == "__main__":
    unittest.main()
