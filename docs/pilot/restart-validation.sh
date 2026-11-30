#!/bin/zsh
# Gateway restart validation helper. READ-ONLY: it never restarts the gateway, installs, or edits anything
# except its own snapshot files.
# Usage (repo root):
#   docs/pilot/restart-validation.sh pre     # before the restart: write a snapshot
#   (owner restarts the gateway: `~/.kiro/crew/kirocrew-bin/kirocrew restart`, when no chat is running)
#   docs/pilot/restart-validation.sh post    # after the restart: write a second snapshot
#   docs/pilot/restart-validation.sh diff    # compare; exit 0 only when the ADF files are unchanged
# Snapshots go to ${ADF_SNAP_DIR:-/tmp/adf-restart-validation}. They hold file hashes and command output, no secrets.
set -u
KC="$HOME/.kiro/crew/kirocrew-bin/kirocrew"
SNAP="${ADF_SNAP_DIR:-/tmp/adf-restart-validation}"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
mode="${1:-}"

snapshot() {
  local out="$1"
  mkdir -p "$SNAP"
  {
    echo "## time $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "## repo HEAD $(git -C "$REPO" rev-parse HEAD)"
    echo "## project agents (sha256)"
    (cd "$REPO/.kiro/agents" && shasum -a 256 adf-*.json .adf-manifest)
    echo "## adf.py status"
    python3 "$REPO/scripts/adf.py" status --dest "$REPO/.kiro/agents"
    echo "## kirocrew agent validate (project)"
    "$KC" agent validate "$REPO/.kiro/agents" 2>&1 | grep -E "Checked|problem"
    echo "## global agents (sha256, kirocrew.json excluded: the gateway rebuilds it on start)"
    (cd "$HOME/.kiro/agents" && ls | grep -v '^kirocrew\.json$' | grep -v '\.lock$' | while read -r f; do [ -f "$f" ] && shasum -a 256 "$f"; done)
    echo "## global adf-* count"
    ls "$HOME/.kiro/agents" | grep -c '^adf-' 
  } > "$out" 2>&1
  echo "wrote $out"
}

case "$mode" in
  pre)  snapshot "$SNAP/pre.txt" ;;
  post) snapshot "$SNAP/post.txt" ;;
  diff)
    [ -f "$SNAP/pre.txt" ] && [ -f "$SNAP/post.txt" ] || { echo "run pre and post first"; exit 1; }
    # ignore the timestamp lines only
    if diff <(grep -v '^## time' "$SNAP/pre.txt") <(grep -v '^## time' "$SNAP/post.txt"); then
      echo "UNCHANGED: ADF files, project status, validate result and global agents match"
    else
      echo "CHANGED: see the diff above"; exit 1
    fi ;;
  *) echo "usage: $0 pre|post|diff"; exit 2 ;;
esac
