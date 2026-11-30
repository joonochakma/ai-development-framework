#!/bin/zsh
# Stage 2b: exact exit codes (the first run printed the exit status of the last command in a pipeline).
export PYTHONDONTWRITEBYTECODE=1
R=${ADF_REPO:?set ADF_REPO to the repository path}
P=${ADF_SCRATCH:?set ADF_SCRATCH to an empty scratch directory}/pilot2
rm -rf $P; mkdir -p $P/agents $P/proj
A() { python3 $R/scripts/adf.py "$@" >$P/last.out 2>&1; echo "rc=$? :: $*" | sed "s#$P#\$P#g"; }
echo '{"name":"kirocrew"}' > $P/agents/kirocrew.json
A install-kiro --dest $P/agents --dry-run
ls -A $P/agents
A install-kiro --dest $P/agents
A install-kiro --dest $P/agents
A sync-kiro --dest $P/agents
A status --dest $P/agents
echo "--- validate only the 8 installed ADF specs with kirocrew"
mkdir -p $P/only; cp $P/agents/adf-*.json $P/only/; kirocrew agent validate $P/only 2>&1 | tail -1
echo "--- inspect one installed spec's tool permissions"
python3 - <<PY
import json,glob
for f in sorted(glob.glob("$P/agents/adf-*.json")):
    d=json.load(open(f)); print(d["name"].ljust(20),"tools=",d["tools"],"allowed=",d["allowedTools"])
PY
echo "--- conflict, force, rollback"
echo '{"name":"adf-qa","prompt":"USER EDIT"}' > $P/agents/adf-qa.json
A install-kiro --dest $P/agents
A install-kiro --dest $P/agents --force
A rollback --dest $P/agents
A rollback --dest $P/agents --force
echo "--- codex"
echo MINE > $P/proj/AGENTS.md
A install-codex --target $P/proj
A install-codex --target $P/proj --output AGENTS.adf.md
cat $P/proj/AGENTS.md
echo "--- unsafe destinations"
ln -s $P/agents $P/link; A install-kiro --dest $P/link
echo x > $P/afile; A install-kiro --dest $P/afile
echo "--- real ~/.kiro/agents unchanged?"
(cd ~/.kiro/agents && find . -type f -exec shasum -a 256 {} + | sort | shasum -a 256)
cat $ADF_SCRATCH/real-agents-before.txt
