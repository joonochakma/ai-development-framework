#!/bin/zsh
# Stage 2: scratch installation pilot. Everything happens under $P. ~/.kiro/agents is never referenced.
export PYTHONDONTWRITEBYTECODE=1
R=${ADF_REPO:?set ADF_REPO to the repository path}
P=${ADF_SCRATCH:?set ADF_SCRATCH to an empty scratch directory}/pilot
rm -rf $P; mkdir -p $P/agents $P/proj
A() { python3 $R/scripts/adf.py "$@"; }
step() { echo; echo "=== $*"; }
sums() { (cd $P/agents && find . -type f -not -name '.adf-*' -not -path './.adf-backup/*' -not -name 'adf-*' -exec shasum -a 256 {} + | sort); }

# unrelated files in the destination, plus a user's own adf-named agent and a user AGENTS.md
echo '{"name":"kirocrew","note":"synthetic stand-in"}' > $P/agents/kirocrew.json
echo '{"name":"my-agent","prompt":"mine"}' > $P/agents/my-agent.json
echo 'notes' > $P/agents/README.txt
echo '{"name":"adf-custom","prompt":"user-owned adf-named file"}' > $P/agents/adf-custom.json
echo 'MY PROJECT RULES' > $P/proj/AGENTS.md
sums > $P/before.txt; shasum -a 256 $P/agents/adf-custom.json $P/proj/AGENTS.md > $P/before2.txt

step "dry run (must write nothing)"; A install-kiro --dest $P/agents --dry-run | tail -4; echo rc=$?
ls -A $P/agents
step "install"; A install-kiro --dest $P/agents; echo rc=$?
step "installed files"; ls -A $P/agents
step "validate the 8 installed specs with kirocrew"; kirocrew agent validate $P/agents 2>&1 | tail -3
step "status"; A status --dest $P/agents; echo rc=$?
step "repeat install (expect all keep, history unchanged)"; A install-kiro --dest $P/agents | awk '{print $1}' | sort | uniq -c; echo rc=$?
python3 -c "import json;print('history entries:',len(json.load(open('$P/agents/.adf-manifest'))['history']))"
step "sync (no change)"; A sync-kiro --dest $P/agents | awk '{print $1}' | sort | uniq -c; echo rc=$?
step "installed bytes equal repo specs"; for f in $R/agents/specs/adf-*.json; do cmp -s $f $P/agents/$(basename $f) && echo same $(basename $f) || echo DIFF $(basename $f); done

step "sync with a changed spec (copy of repo, v2 description) -> update, then rollback -> v1"
rm -rf $P/repo2; mkdir -p $P/repo2; cp -R $R/scripts $R/agents $R/policies $R/workflows $R/templates $R/AGENTS.md $P/repo2/ 2>/dev/null
mkdir -p $P/repo2/agents; cp $R/agents/roles.md $P/repo2/agents/ 2>/dev/null
python3 - <<PY
import json
p="$P/repo2/agents/specs/adf-qa.json"; d=json.load(open(p)); d["description"]=d["description"]+" (v2 pilot change)"; json.dump(d,open(p,"w"),indent=2)
PY
python3 $P/repo2/scripts/adf.py sync-kiro --dest $P/agents | grep -v keep; echo rc=$?
grep -c "v2 pilot change" $P/agents/adf-qa.json
python3 $P/repo2/scripts/adf.py rollback --dest $P/agents; echo rc=$?
grep -c "v2 pilot change" $P/agents/adf-qa.json; cmp $R/agents/specs/adf-qa.json $P/agents/adf-qa.json && echo "adf-qa restored to v1"
step "sync prune: a stale ADF-installed spec is removed, user-owned adf-custom is never pruned"
python3 - <<PY
import json,hashlib
m=json.load(open("$P/agents/.adf-manifest")); b=b'{"name":"adf-stale","prompt":"x"}'
open("$P/agents/adf-stale.json","wb").write(b); m["installed"]["adf-stale.json"]=hashlib.sha256(b).hexdigest(); json.dump(m,open("$P/agents/.adf-manifest","w"))
PY
A sync-kiro --dest $P/agents | grep -E "remove|blocked"; echo rc=$?
ls $P/agents | grep -E "stale|custom"

step "rollback chain (all levels) then unrelated files compared with before"
while A rollback --dest $P/agents >/dev/null 2>&1; do echo rolled back one level; done
ls -A $P/agents
sums > $P/after.txt; diff $P/before.txt $P/after.txt && echo "unrelated files: IDENTICAL"
shasum -a 256 -c $P/before2.txt

step "existing config preservation: user-edited adf-qa.json"
echo '{"name":"adf-qa","prompt":"USER EDIT"}' > $P/agents/adf-qa.json
A install-kiro --dest $P/agents | tail -2; echo "rc=$? (expect 2, file untouched)"; cat $P/agents/adf-qa.json
A install-kiro --dest $P/agents --force | grep -E "conflict|create" | head -3; echo "rc=$?"
ls $P/agents/.adf-backup/*/
A rollback --dest $P/agents; echo rc=$?; cat $P/agents/adf-qa.json

step "Codex: user AGENTS.md preserved"
A install-codex --target $P/proj; echo "rc=$? (expect 2)"; cat $P/proj/AGENTS.md
A install-codex --target $P/proj --output AGENTS.adf.md; echo rc=$?; wc -l $P/proj/AGENTS.adf.md; cat $P/proj/AGENTS.md
A install-codex --target $P/proj --force | tail -1; ls $P/proj

step "final: nothing outside $P was written"; ls -A $HOME/.kiro/agents 2>&1 | head -20
