"""Role permission policy (scripts/adf.py boundary_errors, ROLE_POLICY).
Round 5 delegation boundary plus the round-5 remediation: strict per-role allowlists (M1), the project manager's spawn target
allowlist (M2), spawn_status as the only auto-approvable crew tool (L3), and the mutation gaps the reviews found (L2)."""
import copy, json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import adf

PM = "adf-project-manager"
SPAWN = {"@kirocrew-core/spawn_run", "@kirocrew-core/spawn_sub_agents", "@kirocrew-core/spawn_status"}
SEVEN = ["adf-architect", "adf-developer", "adf-devops", "adf-documentation", "adf-product-analyst", "adf-qa", "adf-reviewer"]
WRITERS = ["adf-developer", "adf-devops", "adf-documentation", "adf-qa"]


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

    def test_every_spec_has_a_policy_and_every_policy_a_spec(self):
        self.assertEqual(set(specs()), set(adf.ROLE_POLICY))

    def test_only_the_project_manager_names_crew_tools_and_exactly_three(self):
        for n, d in specs().items():
            crew = {t for t in d["tools"] if "kirocrew" in t.lower()}
            self.assertEqual(crew, SPAWN if n == PM else set(), n)

    def test_other_seven_opt_out_of_both_servers_exactly(self):
        for n in SEVEN:
            self.assertEqual(sorted(specs()[n]["excludedTools"]), ["@kirocrew-core", "@kirocrew-cron"], n)

    def test_project_manager_auto_approves_only_status_reads(self):
        d = specs()[PM]
        self.assertEqual(d["excludedTools"], ["@kirocrew-cron"])
        self.assertEqual(set(d["allowedTools"]) & SPAWN, {"@kirocrew-core/spawn_status"})
        self.assertNotIn("@kirocrew-core/spawn_run", d["allowedTools"])
        self.assertNotIn("@kirocrew-core/spawn_sub_agents", d["allowedTools"])

    def test_project_manager_spawn_targets_are_exactly_the_seven(self):
        self.assertEqual(specs()[PM]["toolsSettings"], {"subagent": {"availableAgents": SEVEN}})
        self.assertEqual(adf.SPAWN_TARGETS, SEVEN)
        for n in SEVEN:
            self.assertNotIn("toolsSettings", specs()[n], n)

    def test_project_manager_prompt_names_the_targets(self):
        p = specs()[PM]["prompt"]
        for n in SEVEN:
            self.assertIn(n, p)
        self.assertIn("Never spawn kirocrew", p)

    def test_read_only_roles_still_read_only(self):
        for n in adf.READ_ONLY_ROLES:
            self.assertEqual(adf.effective_capabilities(specs()[n]), set(), n)

    def test_new_fields_are_allowed(self):
        self.assertTrue({"excludedTools", "toolsSettings"} <= adf.ALLOWED)
        self.assertTrue(any("unknown field bogus" in e for e in with_specs({"adf-qa": {**specs()["adf-qa"], "bogus": 1}})))


class Mutations(unittest.TestCase):
    def fails(self, name, mutate, needle):
        d = copy.deepcopy(specs()[name])
        mutate(d)
        errs = adf.boundary_errors(d)
        self.assertTrue(any(needle in e for e in errs), (name, needle, errs))
        self.assertTrue(any(needle in e for e in with_specs({name: d})), "check() must report it too")

    def not_allowlisted(self, name, field, entry):
        self.fails(name, lambda d: d.setdefault(field, []).append(entry), f"{field} entry {entry!r} is not in this role's allowlist")

    # ---- M1: anything outside the per-role allowlist ----
    def test_spawn_grants_outside_the_project_manager_fail(self):
        for n in ("adf-reviewer", "adf-developer"):
            for t in sorted(SPAWN):
                self.not_allowlisted(n, "tools", t)

    def test_crew_globs_and_pattern_spellings_fail_in_every_role(self):
        # Crew matches entries as case-folded globs, and a glob server part can reach kirocrew-core (mcp_refs.entry_reaches).
        shapes = ["@k*", "@*core", "@kirocrew-*", "@kirocrew-core", "@kirocrew-core/*", "@kirocrew-core/spawn_*",
                  "@KIROCREW-core", "@KiroCrew-Core/spawn_run", "@kirocrew-cron", "@k?rocrew-core", "@[k]irocrew-core",
                  "@kirocrew-core/", "@kirocrew-core/spawn_run ", " @kirocrew-core/spawn_run", "@kirocrew-core\t"]
        for n in ("adf-reviewer", "adf-qa", PM):
            for t in shapes:
                self.not_allowlisted(n, "tools", t)

    def test_wildcards_fail_in_every_role_and_case(self):
        for w in ("*", "@*", "@builtin", "@BUILTIN", "@Builtin", " * ", "*\n", "?*", "[*]"):
            for n in ("adf-reviewer", "adf-qa", PM):
                self.not_allowlisted(n, "tools", w)

    def test_native_subagent_tools_and_aliases_fail(self):
        # KAS selects its sub-agent tool by id or pattern (kas_subagent_targets._selects_subagent_tool).
        for t in ("use_subagent", "invoke_sub_agent", "subagent", "@subagent", "@subagent/*", "use_*", "*subagent*",
                  "delegate", "task", "crew", "@crew"):
            for n in ("adf-architect", "adf-developer", PM):
                self.not_allowlisted(n, "tools", t)

    def test_unknown_tools_and_case_variants_of_real_tools_fail(self):
        for t in ("FS_WRITE", "Fs_read", "fs_read ", "web_fetch", "use_aws", "memory", "knowledge", "@github", "fs_*"):
            self.not_allowlisted("adf-developer", "tools", t)

    def test_write_tools_fail_in_read_only_roles(self):
        for n in sorted(adf.READ_ONLY_ROLES):
            for t in ("fs_write", "execute_bash"):
                self.not_allowlisted(n, "tools", t)

    def test_duplicates_fail(self):
        self.fails(PM, lambda d: d["tools"].append("@kirocrew-core/spawn_run"), "tools has duplicate entries")
        self.fails("adf-qa", lambda d: d["excludedTools"].append("@kirocrew-core"), "excludedTools has duplicate entries")
        self.fails(PM, lambda d: d["allowedTools"].append("grep"), "allowedTools has duplicate entries")

    def test_unknown_role_name_fails(self):
        d = copy.deepcopy(specs()["adf-qa"])
        d["name"] = "adf-extra"
        self.assertTrue(any("no permission policy" in e for e in adf.boundary_errors(d)))
        self.assertTrue(any("no permission policy" in e for e in with_specs({"adf-extra": d})))

    def test_non_pm_renamed_to_pm_needs_the_full_pm_shape(self):
        d = copy.deepcopy(specs()["adf-qa"])
        d["name"] = PM
        errs = adf.boundary_errors(d)
        self.assertTrue(any("tools must include" in e for e in errs), errs)
        self.assertTrue(any("toolsSettings must be exactly" in e for e in errs), errs)

    def test_non_list_and_non_string_fields_fail(self):
        for field in ("tools", "allowedTools", "excludedTools"):
            for bad in ("@kirocrew-core", {"a": 1}, [1], None, "*"):
                d = copy.deepcopy(specs()["adf-reviewer"])
                d[field] = bad
                self.assertTrue(any(f"{field} must be a list of strings" in e for e in adf.boundary_errors(d)), (field, bad))
                self.assertTrue(with_specs({"adf-reviewer": d}), (field, bad))

    # ---- allowedTools ----
    def test_spawning_is_never_auto_approved(self):
        for t in ("@kirocrew-core/spawn_run", "@kirocrew-core/spawn_sub_agents", "@kirocrew-core", "@kirocrew-core/*"):
            self.not_allowlisted(PM, "allowedTools", t)

    def test_spawn_status_auto_approve_only_for_the_project_manager(self):
        self.not_allowlisted("adf-developer", "allowedTools", "@kirocrew-core/spawn_status")
        self.not_allowlisted("adf-reviewer", "allowedTools", "@kirocrew-core/spawn_status")

    def test_write_tools_are_never_auto_approved(self):
        for n in WRITERS + [PM]:
            for t in ("fs_write", "execute_bash"):
                self.not_allowlisted(n, "allowedTools", t)

    def test_allowed_tools_must_be_a_subset_of_tools(self):
        def drop_status(d):
            d["tools"].remove("@kirocrew-core/spawn_status")
        self.fails(PM, drop_status, "allowedTools must be a subset of tools")
        self.fails("adf-architect", lambda d: d["tools"].remove("grep"), "allowedTools must be a subset of tools")

    def test_pm_missing_a_spawn_tool_fails(self):
        for t in ("@kirocrew-core/spawn_run", "@kirocrew-core/spawn_sub_agents"):
            self.fails(PM, lambda d, t=t: d["tools"].remove(t), "tools must include")

    def test_pm_fourth_crew_tool_fails(self):
        for extra in ("@kirocrew-core/spawn_steer", "@kirocrew-core/memory_recall", "@kirocrew-cron/cron_add",
                      "@kirocrew-core/spawn_continue", "@kirocrew-core/workflow_run", "@kirocrew-core/task_run"):
            self.not_allowlisted(PM, "tools", extra)

    # ---- excludedTools: exact opt-out sets (Crew compares '@server' / '@server/*' exactly and case-sensitively) ----
    def test_missing_opt_out_fails_for_each_server(self):
        for srv in ("kirocrew-core", "kirocrew-cron"):
            self.fails("adf-qa", lambda d, s=srv: d["excludedTools"].remove(f"@{s}"), "excludedTools must be exactly")

    def test_missing_excluded_tools_field_fails(self):
        self.fails("adf-architect", lambda d: d.pop("excludedTools"), "excludedTools must be exactly")
        self.fails(PM, lambda d: d.pop("excludedTools"), "excludedTools must be exactly")

    def test_case_and_space_variants_of_opt_outs_do_not_count(self):
        for v in ("@KiroCrew-Core", "@KIROCREW-CORE", " @kirocrew-core", "@kirocrew-core ", "@kirocrew-core/*",
                  "@kirocrew-core/spawn_run", "@kirocrew-*", "@k*"):
            self.fails("adf-devops", lambda d, v=v: d.update(excludedTools=[v, "@kirocrew-cron"]),
                       f"excludedTools entry {v!r} is not in this role's allowlist")

    def test_pm_excluding_its_own_core_tools_fails(self):
        for v in ("@kirocrew-core", "@kirocrew-core/spawn_run", "@kirocrew-core/*"):
            self.fails(PM, lambda d, v=v: d["excludedTools"].append(v), f"excludedTools entry {v!r} is not in this role's allowlist")

    def test_pm_without_cron_opt_out_fails(self):
        self.fails(PM, lambda d: d.update(excludedTools=[]), "excludedTools must be exactly")

    # ---- servers and settings ----
    def test_any_mcp_servers_field_fails(self):
        for servers in ({"kirocrew-core": {"command": "x"}}, {"crew": {"command": "x"}}, {"KiroCrew-Core": {}}, {}, [], "x"):
            for n in ("adf-reviewer", PM):
                self.fails(n, lambda d, s=servers: d.update(mcpServers=s), "mcpServers is not allowed")

    def test_include_mcp_json_true_fails(self):
        for v in (True, 1, "true"):
            for n in ("adf-reviewer", PM):
                self.fails(n, lambda d, v=v: d.update(includeMcpJson=v), "includeMcpJson must be absent or false")
        d = copy.deepcopy(specs()["adf-reviewer"])
        d["includeMcpJson"] = False
        self.assertEqual(adf.boundary_errors(d), [])

    def test_model_must_be_a_string(self):
        self.fails("adf-qa", lambda d: d.update(model=5), "model must be a string")

    # ---- M2: spawn target allowlist ----
    def test_pm_target_allowlist_must_be_exact(self):
        bad = [
            None, {}, {"subagent": {}}, {"subagent": {"availableAgents": ["*"]}}, {"subagent": {"availableAgents": ["adf-*"]}},
            {"subagent": {"availableAgents": SEVEN + ["kirocrew"]}}, {"subagent": {"availableAgents": SEVEN + [PM]}},
            {"subagent": {"availableAgents": SEVEN[:-1]}}, {"subagent": {"availableAgents": list(reversed(SEVEN))}},
            {"subagent": {"availableAgents": SEVEN, "trustedAgents": SEVEN}},
            {"subagent": {"availableAgents": SEVEN}, "execute_bash": {"allowedCommands": [".*"]}},
            {"agentCrew": {"availableAgents": SEVEN}}, {"subagent": {"availableAgents": [n.upper() for n in SEVEN]}},
        ]
        for v in bad:
            def mut(d, v=v):
                if v is None:
                    d.pop("toolsSettings")
                else:
                    d["toolsSettings"] = v
            self.fails(PM, mut, "toolsSettings must be exactly")

    def test_tools_settings_on_any_other_role_fails(self):
        for n in SEVEN:
            self.fails(n, lambda d: d.update(toolsSettings={"subagent": {"availableAgents": SEVEN}}), "toolsSettings is allowed only")

    def test_read_only_role_with_write_tool_still_fails_read_only_check(self):
        d = copy.deepcopy(specs()["adf-reviewer"])
        d["tools"].append("fs_write")
        self.assertTrue(any("read-only role" in e for e in with_specs({"adf-reviewer": d})))


class InstallGate(unittest.TestCase):
    def _bad_specs(self, dest_cmd):
        bad = copy.deepcopy(specs()["adf-reviewer"])
        bad["tools"].append("@kirocrew-core/spawn_run")
        orig = adf.SPECS
        with tempfile.TemporaryDirectory() as s, tempfile.TemporaryDirectory() as dest:
            for n, d in {**specs(), "adf-reviewer": bad}.items():
                (Path(s) / f"{n}.json").write_text(json.dumps(d))
            adf.SPECS = Path(s)
            try:
                rc = adf.main([dest_cmd, "--dest", dest])
            finally:
                adf.SPECS = orig
            return rc, [p.name for p in Path(dest).iterdir()]

    def test_install_refuses_a_spec_that_breaks_the_boundary(self):
        self.assertEqual(self._bad_specs("install-kiro"), (1, []))

    def test_sync_refuses_a_spec_that_breaks_the_boundary(self):
        self.assertEqual(self._bad_specs("sync-kiro"), (1, []))

    def test_install_keeps_the_boundary_fields_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as dest:
            self.assertEqual(adf.main(["install-kiro", "--dest", dest]), 0)
            for f in adf.spec_files():
                self.assertEqual((Path(dest) / f.name).read_bytes(), f.read_bytes())


if __name__ == "__main__":
    unittest.main()
