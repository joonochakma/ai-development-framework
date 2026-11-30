"""Delegation boundary: only adf-project-manager may spawn, through exactly three tools; every other role opts out of Kiro Crew's
default servers (kirocrew-core carries the spawn tools). Rules and reason: scripts/adf.py boundary_errors."""
import copy, json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import adf

PM = "adf-project-manager"
SPAWN = {"@kirocrew-core/spawn_run", "@kirocrew-core/spawn_sub_agents", "@kirocrew-core/spawn_status"}


def specs():
    return {f.stem: json.loads(f.read_text()) for f in adf.spec_files()}


def with_specs(mutated):
    """Run adf.check() against a temp copy of the specs where `mutated` {name: spec} replaces the real ones."""
    orig = adf.SPECS
    with tempfile.TemporaryDirectory() as s:
        for n, d in {**specs(), **mutated}.items():
            (Path(s) / f"{n}.json").write_text(json.dumps(d))
        adf.SPECS = Path(s)
        try:
            return adf.check()
        finally:
            adf.SPECS = orig


class RealSpecs(unittest.TestCase):
    def test_all_real_specs_pass(self):
        self.assertEqual(adf.check(), [])
        for n, d in specs().items():
            self.assertEqual(adf.boundary_errors(d), [], n)

    def test_only_the_project_manager_names_crew_tools_and_exactly_three(self):
        for n, d in specs().items():
            crew = {t for t in d["tools"] + d.get("allowedTools", []) if "kirocrew" in t.lower()}
            self.assertEqual(crew, SPAWN if n == PM else set(), n)

    def test_other_seven_opt_out_of_both_servers(self):
        others = [n for n in specs() if n != PM]
        self.assertEqual(len(others), 7)
        for n in others:
            self.assertTrue({"@kirocrew-core", "@kirocrew-cron"} <= set(specs()[n]["excludedTools"]), n)

    def test_project_manager_opts_out_of_cron_and_does_not_auto_approve_spawns(self):
        d = specs()[PM]
        self.assertIn("@kirocrew-cron", d["excludedTools"])
        self.assertFalse(set(d["allowedTools"]) & SPAWN)

    def test_read_only_roles_still_read_only(self):
        for n in adf.READ_ONLY_ROLES:
            self.assertEqual(adf.effective_capabilities(specs()[n]), set(), n)

    def test_excluded_tools_is_an_allowed_field(self):
        self.assertIn("excludedTools", adf.ALLOWED)
        self.assertTrue(any("unknown field bogus" in e for e in with_specs({"adf-qa": {**specs()["adf-qa"], "bogus": 1}})))


class Mutations(unittest.TestCase):
    def fails(self, name, mutate, needle):
        d = copy.deepcopy(specs()[name])
        mutate(d)
        errs = adf.boundary_errors(d)
        self.assertTrue(any(needle in e for e in errs), (name, needle, errs))
        self.assertTrue(any(needle in e for e in with_specs({name: d})), "check() must report it too")

    def test_reviewer_with_a_spawn_grant_fails(self):
        self.fails("adf-reviewer", lambda d: d["tools"].append("@kirocrew-core/spawn_run"), "only adf-project-manager may name crew tools")

    def test_writer_with_a_spawn_grant_fails(self):
        self.fails("adf-developer", lambda d: d["tools"].append("@kirocrew-core/spawn_sub_agents"), "only adf-project-manager may name crew tools")

    def test_missing_opt_out_fails_for_each_server(self):
        for srv in ("kirocrew-core", "kirocrew-cron"):
            self.fails("adf-qa", lambda d, s=srv: d["excludedTools"].remove(f"@{s}"), f"excludedTools must contain '@{srv}'")

    def test_missing_excluded_tools_field_fails(self):
        self.fails("adf-architect", lambda d: d.pop("excludedTools"), "excludedTools must contain '@kirocrew-core'")

    def test_per_tool_exclusion_is_not_an_opt_out(self):
        # Crew's opt-out is exactly '@server' or '@server/*'. A per-tool exclusion mounts the server, so it must not satisfy the rule.
        self.fails("adf-devops", lambda d: d.update(excludedTools=["@kirocrew-core/spawn_run", "@kirocrew-cron"]), "excludedTools must contain '@kirocrew-core'")

    def test_wildcard_grants_fail_in_any_role(self):
        for w in ("*", "@*", "@builtin", " * "):
            for n in ("adf-reviewer", "adf-qa", PM):
                self.fails(n, lambda d, w=w: d["tools"].append(w), "wildcard grant")

    def test_crew_server_whole_or_glob_fails(self):
        for t in ("@kirocrew-core", "@kirocrew-cron", "@kirocrew-*", "@KIROCREW-core"):
            self.fails("adf-documentation", lambda d, t=t: d["tools"].append(t), "only adf-project-manager may name crew tools")

    def test_hand_declared_crew_server_fails(self):
        for n in ("adf-reviewer", PM):
            self.fails(n, lambda d: d.update(mcpServers={"kirocrew-core": {"command": "x"}}), "hand-declared kirocrew server")

    def test_pm_whole_server_grant_fails(self):
        self.fails(PM, lambda d: d["tools"].append("@kirocrew-core"), "crew tools must be exactly")

    def test_pm_fourth_crew_tool_fails(self):
        for extra in ("@kirocrew-core/spawn_steer", "@kirocrew-core/memory_recall", "@kirocrew-cron/cron_create"):
            self.fails(PM, lambda d, e=extra: d["tools"].append(e), "crew tools must be exactly")

    def test_pm_missing_a_spawn_tool_fails(self):
        self.fails(PM, lambda d: d["tools"].remove("@kirocrew-core/spawn_status"), "crew tools must be exactly")

    def test_pm_without_cron_opt_out_fails(self):
        self.fails(PM, lambda d: d.update(excludedTools=[]), "excludedTools must contain '@kirocrew-cron'")

    def test_pm_excluding_its_own_core_tools_fails(self):
        self.fails(PM, lambda d: d["excludedTools"].append("@kirocrew-core"), "must not remove its delegation tools")
        self.fails(PM, lambda d: d["excludedTools"].append("@kirocrew-core/spawn_run"), "must not remove its delegation tools")

    def test_pm_auto_approving_spawns_fails(self):
        self.fails(PM, lambda d: d["allowedTools"].append("@kirocrew-core/spawn_run"), "spawn tools must not be in allowedTools")

    def test_non_list_excluded_tools_fails(self):
        for bad in ("@kirocrew-core", {"a": 1}, [1], None):
            d = copy.deepcopy(specs()["adf-reviewer"])
            d["excludedTools"] = bad
            self.assertTrue(adf.boundary_errors(d), bad)
            self.assertTrue(with_specs({"adf-reviewer": d}), bad)

    def test_read_only_role_with_write_tool_still_fails(self):
        d = copy.deepcopy(specs()["adf-reviewer"])
        d["tools"].append("fs_write")
        self.assertTrue(any("read-only role" in e for e in with_specs({"adf-reviewer": d})))


class InstallGate(unittest.TestCase):
    def test_install_refuses_a_spec_that_breaks_the_boundary(self):
        bad = copy.deepcopy(specs()["adf-reviewer"])
        bad["tools"].append("@kirocrew-core/spawn_run")
        orig = adf.SPECS
        with tempfile.TemporaryDirectory() as s, tempfile.TemporaryDirectory() as dest:
            for n, d in {**specs(), "adf-reviewer": bad}.items():
                (Path(s) / f"{n}.json").write_text(json.dumps(d))
            adf.SPECS = Path(s)
            try:
                self.assertEqual(adf.main(["install-kiro", "--dest", dest]), 1)
            finally:
                adf.SPECS = orig
            self.assertEqual([p.name for p in Path(dest).iterdir()], [])

    def test_install_keeps_the_boundary_fields_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as dest:
            self.assertEqual(adf.main(["install-kiro", "--dest", dest]), 0)
            for f in adf.spec_files():
                self.assertEqual((Path(dest) / f.name).read_bytes(), f.read_bytes())
                self.assertEqual(json.loads((Path(dest) / f.name).read_text())["excludedTools"], json.loads(f.read_text())["excludedTools"])


if __name__ == "__main__":
    unittest.main()
