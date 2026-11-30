#!/bin/zsh
# Demo step 5: documentation role records the handover; validation; reservation release.
export PYTHONDONTWRITEBYTECODE=1
R=${ADF_REPO:?set ADF_REPO}
DEMO=${ADF_SCRATCH:?set ADF_SCRATCH}/demo
C() { python3 $R/scripts/adf_coord.py --state $DEMO/.adf-state "$@"; }
cd $DEMO
sed -i '' 's/^- Session: PENDING-ID$/- Session: e526550f26a81ab4/' docs/review/review-record-demo.md
git add docs/review/review-record-demo.md; git commit -q -m "DEMO-1: add separate-session review record"
CODE=a70ead8
mkdir -p docs/handovers
cat > docs/handovers/DEMO-1.md <<H
# Handover: DEMO-1
- Task ID / reservation owner: DEMO-1 / adf-developer
- Repository / branch / commit: demo / feature/demo-1 / $CODE
- Working tree status: clean; later commits only add the review record and this handover
- Scope and acceptance criteria: add slugify helper with unit tests; ASCII only by design
- Changes and decisions: src/slug.py and tests/test_slug.py
- Commands and actual results: python3 -m unittest discover -s tests -> Ran 3 tests, OK
- Independent review evidence: reviewer=demo-reviewer-session session=e526550f26a81ab4 record=docs/review/review-record-demo.md
- Blockers and next action: reviewer conditions: document or handle non-ASCII input and empty slugs, add edge-case tests
- Usage metrics: reviewer 0.40 credits
- Status: reviewed (separate agent session, PASS WITH CONDITIONS; not human review)
H
echo "=== validate handover (status reviewed, record in repo)"
C validate-handover docs/handovers/DEMO-1.md --root $DEMO; echo rc=$?
echo "=== negative: forged record path and wrong commit"
sed 's#record=docs/review/review-record-demo.md#record=/etc/hosts#' docs/handovers/DEMO-1.md > $DEMO/.adf-state/forged.md
C validate-handover $DEMO/.adf-state/forged.md --root $DEMO; echo "forged path rc=$?"
sed "s#/ $CODE\$#/ 9312d80#" docs/handovers/DEMO-1.md > $DEMO/.adf-state/wrongcommit.md
C validate-handover $DEMO/.adf-state/wrongcommit.md --root $DEMO; echo "wrong commit rc=$?"
git add docs/handovers/DEMO-1.md; git commit -q -m "DEMO-1: handover"
C log --task DEMO-1 --agent adf-documentation --status reviewed --commit $CODE --review "reviewer=demo-reviewer-session session=e526550f26a81ab4" --note "handover docs/handovers/DEMO-1.md"; echo log-rc=$?
echo "=== release reservation with the owner's token"
C release --task DEMO-1 --owner adf-developer --token "$(cat .adf-state/demo-token)"; echo rc=$?
rm -f .adf-state/demo-token
C list; echo "list rc=$? (empty = released)"
echo "=== activity log (redacted fields, token never logged)"
cat .adf-state/activity.jsonl | python3 -c "import sys,json;[print(json.loads(l)['event'],json.loads(l).get('agent'),json.loads(l).get('status','')) for l in sys.stdin]"
grep -c -i token .adf-state/activity.jsonl
git status --short; git log --oneline
