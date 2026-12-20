#!/usr/bin/env bash
# Copy a ready-made trial project, then install persistent mode into it.
# Usage: scripts/make_trial.sh <todo-app|shop-web|game-3d> <destination> [tools...]
#   tools default to "zoo-code" (Zoo Code). Use "all" for every target.
set -euo pipefail

SRC="$(cd "$(dirname "$0")/.." && pwd)"
NAME="${1:-}"
DEST="${2:-}"
[ -n "$NAME" ] && [ -n "$DEST" ] || { echo "usage: make_trial.sh <todo-app|shop-web|game-3d> <destination> [tools...]"; exit 1; }
[ -d "$SRC/examples/$NAME" ] || { echo "no such example: $NAME"; ls "$SRC/examples"; exit 1; }
shift 2
TOOLS=("${@:-zoo-code}")

mkdir -p "$DEST"
DEST="$(cd "$DEST" && pwd)"
[ -z "$(ls -A "$DEST")" ] || { echo "$DEST is not empty. Pick an empty folder."; exit 1; }

cp -R "$SRC/examples/$NAME/." "$DEST/"
echo "Copied example: $NAME -> $DEST"

ARGS=()
for t in "${TOOLS[@]}"; do ARGS+=(--tool "$t"); done
python3 "$SRC/scripts/install.py" --project "$DEST" "${ARGS[@]}"

echo
echo "---"
echo "Trial project ready: $DEST"
GATES_TEXT="$(tr '\n' ';' < "$DEST/.persistent-mode/GATES")"
echo "Gates: $GATES_TEXT"
echo "It fails on purpose right now. That failure is the task."
echo
echo "Next:"
echo "  cd $DEST && git init -q && git add -A && git commit -qm baseline   # a baseline makes progress visible"
echo "  python3 $SRC/scripts/install.py --project $DEST --check   # check the setup first"
echo "  git status should show nothing from .persistent-mode/ (that is the point)."
echo "  Zoo Code: open that folder, pick Persistent Builder, turn on Auto-Approve + follow-up timer,"
echo "            set Max Requests, then send: Read .persistent-mode/TASKS.md and STATE.md, then do one round."
