"""Usage: <bundled python3.12 of KiroCrew.app> project_wire.py <repo path>
Offline and read-only. For the project manager and the reviewer, treated as USER-LEVEL custom agents (after a global install), prints
what Kiro Crew would send to the KAS engine after adding its default servers: `tools`, `allowedTools`, `excludedTools`,
`permissions`, `mcpServers` keys. Shows what is SENT, not what KAS enforces. `managed_mcp_spec_entry` is a placeholder (see
verify_default_servers.py). Writes nothing."""
import json, sys
from kiro_crew import agent as _a
_a.managed_mcp_spec_entry = lambda s: {"command": "placeholder", "args": []}
from kiro_crew.acp import default_crew_servers as d, kas_agents as k

for n in ("adf-project-manager", "adf-reviewer"):
    spec = json.load(open(f"{sys.argv[1]}/agents/specs/{n}.json"))
    out = d.with_default_crew_servers(n, spec)
    try:
        w = k.to_client_custom_agent(n, out, spec["prompt"])
    except Exception as e:  # report, do not hide
        print(n, "PROJECTION ERROR", type(e).__name__, str(e)[:300])
        continue
    keep = {x: w[x] for x in ("tools", "allowedTools", "excludedTools", "permissions") if x in w}
    keep["mcpServers"] = sorted((w.get("mcpServers") or {}).keys()) if isinstance(w.get("mcpServers"), dict) else w.get("mcpServers")
    print(n, json.dumps(keep, sort_keys=True))
