"""Usage: <bundled python3.12 of KiroCrew.app> verify_default_servers.py <repo path>
Offline and read-only. Feeds each ADF spec (as a USER-LEVEL custom agent, i.e. after a global install) through Kiro Crew's own
`with_default_crew_servers` and prints what Crew would add: managed servers, `tools` grants, opt-outs.
Only `managed_mcp_spec_entry` is replaced by a placeholder, because outside the gateway it cannot build the real launch entry and
would hide the logic under test. Nothing is written, no gateway or session is touched, no credential is read.
Exit 0 only when: every non-PM role gets NO crew server, and the PM gets only kirocrew-core with exactly its three spawn grants."""
import glob, json, sys

PLACEHOLDER = {"command": "placeholder", "args": []}
from kiro_crew import agent as _agent
_agent.managed_mcp_spec_entry = lambda server: dict(PLACEHOLDER)  # same call site the helper imports at run time
from kiro_crew.acp import default_crew_servers as d

PM = "adf-project-manager"
SPAWN = {"@kirocrew-core/spawn_run", "@kirocrew-core/spawn_sub_agents", "@kirocrew-core/spawn_status"}
bad = []
for f in sorted(glob.glob(sys.argv[1] + "/agents/specs/adf-*.json")):
    spec = json.load(open(f))
    name = spec["name"]
    out = d.with_default_crew_servers(name, spec)
    servers = sorted((out.get("mcpServers") or {}).keys())
    crew_tools = sorted(t for t in out.get("tools", []) if isinstance(t, str) and t.startswith("@"))
    print(f"{name}: custom={d.is_custom_agent(name, spec)} mcpServers={servers} crew_tools={crew_tools}")
    if name == PM:
        if servers != ["kirocrew-core"] or set(crew_tools) != SPAWN:
            bad.append(name)
    elif servers or crew_tools:
        bad.append(name)
print("RESULT:", "BOUNDARY HOLDS" if not bad else f"BOUNDARY BROKEN for {bad}")
sys.exit(1 if bad else 0)
