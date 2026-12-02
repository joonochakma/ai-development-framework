#!/bin/zsh
# Disposable collaboration demo, steps 1-3. Everything lives in $DEMO. Role labels name which ADF role each step stands for;
# the steps are executed by the author session (the adf-* agents could not be started from here; see the pilot report).
export PYTHONDONTWRITEBYTECODE=1
R=${ADF_REPO:?set ADF_REPO}
DEMO=${ADF_SCRATCH:?set ADF_SCRATCH}/demo
C() { python3 $R/scripts/adf_coord.py --state $DEMO/.adf-state "$@"; }
rm -rf $DEMO; mkdir -p $DEMO; cd $DEMO
git init -q -b main; git config user.email demo@example.invalid; git config user.name demo
printf '.adf-state/\n__pycache__/\n' > .gitignore; echo "# demo" > README.md; git add . ; git commit -q -m "demo: init"

echo "=== 1. project manager assigns DEMO-1"
C reserve --task DEMO-1 --owner adf-developer --branch feature/demo-1 --paths src tests --source "backlog: add slugify helper" > $DEMO/.adf-state/reserve.out; echo rc=$?
grep -v "^token:" $DEMO/.adf-state/reserve.out
TOKEN=$(grep "^token:" $DEMO/.adf-state/reserve.out | cut -d' ' -f2); echo "token captured (length ${#TOKEN}), not printed"
echo "--- duplicate reservation attempt by another agent"
C reserve --task DEMO-1 --owner adf-devops; echo rc=$?
C reserve --task DEMO-2 --owner adf-devops --paths src/x; echo "overlapping paths rc=$?"
C log --task DEMO-1 --agent adf-project-manager --status "in progress" --note "assigned to adf-developer"; echo log-rc=$?

echo "=== 2. developer implements on feature/demo-1"
git switch -q -c feature/demo-1
mkdir -p src tests
cat > src/slug.py <<'PY'
import re


def slugify(text):
    """Lowercase, keep ASCII letters and digits, join words with single hyphens."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return "-".join(words)
PY
cat > tests/test_slug.py <<'PY'
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from slug import slugify


class Slug(unittest.TestCase):
    def test_basic(self): self.assertEqual(slugify("Hello, World!"), "hello-world")
    def test_spaces_and_digits(self): self.assertEqual(slugify("  Release 2  notes "), "release-2-notes")
    def test_empty(self): self.assertEqual(slugify("!!!"), "")
PY
git add src tests; git commit -q -m "DEMO-1: add slugify helper and tests"
C log --task DEMO-1 --agent adf-developer --status implemented --branch feature/demo-1 --commit $(git rev-parse --short HEAD) --tests "3 unit tests written"; echo log-rc=$?
C renew --task DEMO-1 --owner adf-developer --token "$TOKEN"; echo "renew with token rc=$?"
C release --task DEMO-1 --owner adf-developer; echo "release without token rc=$? (expected 2)"

echo "=== 3. qa validates"
OUT=$(python3 -m unittest discover -s tests 2>&1 | tail -3); echo "$OUT"
C log --task DEMO-1 --agent adf-qa --status implemented --commit $(git rev-parse --short HEAD) --tests "$(echo $OUT | tr '\n' ' ')"; echo log-rc=$?
echo "$TOKEN" > $DEMO/.adf-state/demo-token   # kept in the 0700 state dir for the release step; never committed
git log --oneline
