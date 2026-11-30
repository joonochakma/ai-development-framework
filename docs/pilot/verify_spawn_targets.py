"""Offline check of the project manager's spawn target allowlist with Kiro Crew's OWN gate functions (round-5 M2).
Run with the Python bundled in KiroCrew.app (it has kiro_crew importable):
  /Applications/KiroCrew.app/Contents/Resources/backend-dist/kirocrew-backend-arm64/bin/python3.12 docs/pilot/verify_spawn_targets.py <repo>
Reads the repo spec; starts nothing; writes nothing. It shows what the spawn gate decides for a given parent spec and target
name. It does not show that a live spawn_run reaches this gate; that needs the live exercise in docs/pilot/autonomous-exercise.md."""
import json, sys
from pathlib import Path
from kiro_crew.subagent_parts import spawn_allowlists as sa
from kiro_crew import subagent as ap  # the module that wires agent_policy to its dependencies

spec = json.loads((Path(sys.argv[1]) / "agents/specs/adf-project-manager.json").read_text())
allow = sa.spawn_allowlist(spec)
print("declared availableAgents:", list(allow) if allow is not None else None)
policy = ("adf-project-manager", (allow,), ())
cases = ["adf-architect", "adf-developer", "adf-devops", "adf-documentation", "adf-product-analyst", "adf-qa", "adf-reviewer",
         "adf-project-manager", "kirocrew", "kirocrew-research", "kirocrew-worker", "ADF-QA", "adf-qa-x", "adf-*", "adf-evil",
         "mate", "kiro_default"]
bad = 0
for target in cases:
    reason = ap._vet_parent_available_agents(policy, target)
    want_allowed = target in allow
    verdict = "ALLOWED" if reason is None else "REFUSED"
    ok = (reason is None) == want_allowed
    bad += not ok
    print(f"{'ok ' if ok else 'BAD'} {verdict:8} {target}")
# A spec without the key allows everything (kiro-cli's "omit to allow all"): show that the key is what makes the difference.
no_key = {k: v for k, v in spec.items() if k != "toolsSettings"}
print("without toolsSettings, kirocrew is", "ALLOWED" if ap._vet_parent_available_agents(("adf-project-manager",
      tuple(x for x in (sa.spawn_allowlist(no_key),) if x is not None), ()), "kirocrew") is None else "REFUSED")
print("RESULT:", "TARGETS RESTRICTED" if bad == 0 else f"{bad} UNEXPECTED")
sys.exit(1 if bad else 0)
