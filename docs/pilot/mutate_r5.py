"""Mutation check of the round-5 permission policy. Runs only on a throwaway copy of the repo.
Usage: python3 mutate_r5.py <repo>  (copies it to $KIROCREW_SCRATCH/mut-r5, never touches <repo>)."""
import os, shutil, subprocess, sys
from pathlib import Path

SRC = Path(sys.argv[1])
DST = Path(os.environ["KIROCREW_SCRATCH"]) / "mut-r5"
MUTANTS = {
    "no duplicate check": ("    if len(set(value)) != len(value):", "    if False:"),
    "strip before allowlist": ("for t in value if t not in allowed]", "for t in value if t.strip() not in allowed]"),
    "case-fold before allowlist": ("for t in value if t not in allowed]", "for t in value if t.lower() not in {a.lower() for a in allowed}]"),
    "no required spawn tools": ("not pol[\"required\"] <= set(tools)", "False"),
    "status auto-approve for all roles": ("(AUTO_APPROVABLE_CREW if name == DELEGATOR else set())", "AUTO_APPROVABLE_CREW"),
    "spawn_run auto-approvable": ('AUTO_APPROVABLE_CREW = {"@kirocrew-core/spawn_status"}', 'AUTO_APPROVABLE_CREW = {"@kirocrew-core/spawn_status", "@kirocrew-core/spawn_run"}'),
    "no subset check": ("not set(allowed) <= set(tools):", "False:"),
    "excluded subset not equal": ("set(excluded) != pol[\"excluded\"]", "not set(excluded) <= pol[\"excluded\"]"),
    "mcpServers only when non-empty": ('if "mcpServers" in spec:', 'if spec.get("mcpServers"):'),
    "includeMcpJson only True": ('if spec.get("includeMcpJson", False) is not False:', 'if spec.get("includeMcpJson") is True:'),
    "no PM toolsSettings check": ("if spec.get(\"toolsSettings\") != DELEGATOR_TOOLS_SETTINGS:", "if False:"),
    "no non-PM toolsSettings check": ('elif "toolsSettings" in spec:', "elif False:"),
    "unknown role allowed": ("    if pol is None:\n        return [", "    if pol is None:\n        return []\n        return ["),
    "no model check": ('if "model" in spec and not isinstance(spec["model"], str):', "if False:"),
    "boundary not called from check": ("        errs.extend(boundary_errors(d))", "        pass"),
    "spawn targets with glob": ("SPAWN_TARGETS = sorted(r for r in ROLE_POLICY if r != DELEGATOR)", 'SPAWN_TARGETS = ["adf-*"]'),
    "writer tools for read-only roles": ('{"tools": READ_TOOLS, "required"', '{"tools": READ_TOOLS | WRITE_TOOLS, "required"'),
}


def run_tests():
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=DST, capture_output=True, text=True,
                       env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    last = [l for l in r.stderr.splitlines() if l.startswith(("OK", "FAILED"))]
    return r.returncode, (last[-1] if last else r.stderr[-200:])


shutil.rmtree(DST, ignore_errors=True)
shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns(".git", ".kiro", ".adf-state", "__pycache__"))
target = DST / "scripts" / "adf.py"
orig = target.read_text()
print("baseline:", run_tests())
survivors = []
for label, (a, b) in MUTANTS.items():
    if a not in orig:
        print(f"SKIP (pattern not found): {label}"); survivors.append(label + " (pattern missing)"); continue
    target.write_text(orig.replace(a, b, 1))
    rc, line = run_tests()
    print(f"{'caught  ' if rc else 'SURVIVED'} {label}: {line}")
    if not rc:
        survivors.append(label)
target.write_text(orig)
print("survivors:", survivors)
shutil.rmtree(DST, ignore_errors=True)
