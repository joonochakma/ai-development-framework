"""Usage: python3.12 project_kas.py <repo path>   (the Python bundled with Kiro Crew; needs kiro_crew importable)
Offline: project each ADF spec the way Kiro Crew's KAS backend would, and print the permission-relevant result.
Pure function call, no gateway, no session, nothing written. This shows what Crew SENDS to KAS, not what KAS enforces."""
import json, sys, glob
from kiro_crew.acp import kas_agents as k

R = sys.argv[1] + "/agents/specs"
for f in sorted(glob.glob(R + "/adf-*.json")):
    spec = json.load(open(f))
    try:
        out = k.to_client_custom_agent(spec["name"], spec, spec["prompt"])
    except Exception as e:  # report, do not hide
        print(spec["name"], "PROJECTION ERROR", type(e).__name__, e); continue
    keep = {x: out[x] for x in out if x in ("name", "tools", "allowedTools", "permissions", "model", "mcpServers", "description")}
    keep["prompt_len"] = len(out.get("prompt", ""))
    print(json.dumps(keep, sort_keys=True))
    print("   all keys:", sorted(out))
