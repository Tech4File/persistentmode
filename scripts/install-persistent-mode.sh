#!/usr/bin/env bash
# persistent-mode: installs into the folder you are standing in. Nothing else.
#
# No folder names are assumed and nothing is searched for: no downloads folder, no home scan,
# no moving of your files, no path to type out. The project is where your terminal already is.
#
#   cd <your project>                    # the folder you want the job in
#   bash <path-to-this-script>           # run it; that is all
#
#   bash <path-to-this-script> . zoo-code        # optional: project folder, then tool
#   bash <path-to-this-script> --check .         # verify an existing install, change nothing
#   PM_ZIP=/where/you/put/it.zip bash …          # only if the zip is somewhere unusual
#
# The zip is looked for in exactly two places: next to this script, then the current folder.
# It is unpacked into a temporary folder that is deleted when the run ends.

set -u

SELF=$(cd "$(dirname "$0")" && pwd)/$(basename "$0")
SELF_DIR=$(dirname "$SELF")

say() { printf '%s\n' "$*"; }
head1() { printf '\n== %s\n' "$*"; }
die() { printf '\n[stop] %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------- arguments
CHECK_ONLY=0
ARGS=()
EXTRA=()                                  # installer flags pass straight through
for a in "$@"; do
  case "$a" in
    --check) CHECK_ONLY=1 ;;
    -h|--help) sed -n '2,15p' "$SELF"; exit 0 ;;
    -*) EXTRA+=("$a") ;;                   # --lite, --explain, --tool, --no-gitignore, ...
    *) ARGS+=("$a") ;;
  esac
done
PROJ="${ARGS[0]:-$PWD}"
TOOL="${ARGS[1]:-}"

# ---------------------------------------------------------------- python
PY=""
for cand in python3 python; do
  if command -v "$cand" >/dev/null 2>&1 &&
     "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' 2>/dev/null; then
    PY="$cand"; break
  fi
done
[ -n "$PY" ] || die "Python 3.8+ is required and was not found (NixOS: add pkgs.python3 to dev.nix;
Debian/Ubuntu: sudo apt install python3; macOS: brew install python3)"

# ---------------------------------------------------------------- where we are
[ -d "$PROJ" ] || die "not a folder: $PROJ"
PROJ=$(cd "$PROJ" && pwd)
say "here:    $PROJ"
say "python:  $($PY -V 2>&1)"

if [ -f "$PROJ/install.py" ] && { [ -d "$PROJ/payload" ] || [ -d "$PROJ/tool-files" ]; }; then
  die "$PROJ is the download itself, not a project. Move to the folder you want the job in and
run this again:
    cd <your project>
    bash \"$SELF\""
fi

# ---------------------------------------------------------------- already unpacked next to us, or a zip next to us
KIT=""
TMPDIR_KIT=""
cleanup() { [ -n "$TMPDIR_KIT" ] && rm -rf "$TMPDIR_KIT"; }
trap cleanup EXIT INT TERM

find_zip() {
  for d in "$SELF_DIR" "$PWD"; do
    for f in "$d"/persistent-mode-*.zip; do
      [ -f "$f" ] && { printf '%s\n' "$f"; return 0; }
    done
  done
  return 1
}

if [ -n "${PM_ZIP:-}" ]; then
  ZIP="$PM_ZIP"
  [ -f "$ZIP" ] || die "PM_ZIP is not a file: $ZIP"
elif [ -f "$SELF_DIR/install.py" ]; then
  KIT="$SELF_DIR"                       # the kit is already unpacked here: use it as it lies
  ZIP=""
else
  ZIP=$(find_zip) || die "no persistent-mode-*.zip next to this script or in this folder.
Put the zip beside the script, or point at it: PM_ZIP=/path/to/the.zip bash \"$SELF\""
fi

# ---------------------------------------------------------------- unpack beside nothing: a temp folder, deleted after
if [ -z "$KIT" ]; then
  head1 "Unpacking (temporary, removed when this finishes)"
  say "zip:     $ZIP"
  TMPDIR_KIT=$(mktemp -d "${TMPDIR:-/tmp}/pm-kit.XXXXXX") || die "could not create a temp folder"
  if command -v unzip >/dev/null 2>&1; then
    unzip -q -o "$ZIP" -d "$TMPDIR_KIT" || die "unzip failed on $ZIP"
  else
    "$PY" -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$ZIP" "$TMPDIR_KIT" \
      || die "could not unpack $ZIP"
  fi
  inner=$(find "$TMPDIR_KIT" -maxdepth 1 -mindepth 1 -type d | head -n 1)
  [ -n "$inner" ] || die "the zip did not unpack to a folder"
  KIT="$inner"
fi
INSTALL="$KIT/install.py"
[ -f "$INSTALL" ] || die "install.py is missing from the download: $INSTALL"
say "using:   $KIT"

# ---------------------------------------------------------------- check only?
if [ "$CHECK_ONLY" -eq 1 ]; then
  head1 "Check (nothing is written)"
  "$PY" "$INSTALL" --project "$PROJ" --check
  exit $?
fi

if printf '%s ' "${EXTRA[@]:-}" | grep -q -- "--explain"; then
  "$PY" "$INSTALL" --project "$PROJ" "${EXTRA[@]}"
  exit $?
fi

# ---------------------------------------------------------------- prove the installer works on this machine
head1 "Self-test first (runs in a temp folder, touches nothing of yours)"
"$PY" "$INSTALL" --self-test || die "the self-test failed above; send that output and stop here."
say "self-test: ok"

# ---------------------------------------------------------------- install into the folder we are in
head1 "Installing into $PROJ"
if [ -n "$TOOL" ]; then
  "$PY" "$INSTALL" --project "$PROJ" --tool "$TOOL" --update "${EXTRA[@]:-}"
else
  "$PY" "$INSTALL" --project "$PROJ" --update "${EXTRA[@]:-}"
fi

# ---------------------------------------------------------------- ask about the agent, only if nothing was detected
check=$("$PY" "$INSTALL" --project "$PROJ" --check 2>&1)
LITE=0
printf '%s ' "${EXTRA[@]:-}" | grep -q -- "--lite" && LITE=1
if [ "$LITE" -eq 0 ] && printf '%s' "$check" | grep -q "tools detected: none"; then
  head1 "Which agent do you use in this project?"
  say "  1) Zoo Code      2) Kilo Code      3) Cline       4) Claude Code"
  say "  5) Cursor        6) Copilot        7) Gemini CLI  8) Devin / Windsurf"
  say "  9) Antigravity   0) none, just the hidden folder"
  printf 'Pick a number [1]: '
  read -r t
  case "$t" in
    2) TOOL=kilo ;; 3) TOOL=cline ;; 4) TOOL=claude-code ;; 5) TOOL=cursor ;;
    6) TOOL=copilot ;; 7) TOOL=gemini ;; 8) TOOL=devin ;; 9) TOOL=antigravity ;;
    0) TOOL="" ;; *) TOOL=zoo-code ;;
  esac
  if [ -n "$TOOL" ]; then
    "$PY" "$INSTALL" --project "$PROJ" --tool "$TOOL" --update
  fi
fi

# ---------------------------------------------------------------- verdict
head1 "Check"
"$PY" "$INSTALL" --project "$PROJ" --check

say ""
say "The job lives in: $PROJ/.persistent-mode/"
say "Next:"
say "  1. this folder ($PROJ) is the workspace to open in your editor"
say "  2. reload the window once, pick the persistent mode (Persistent Builder in Zoo)"
say "  3. say what you want built - it writes the end state into .persistent-mode/TASKS.md first"
say ""
say "Again later (refreshes, keeps your TASKS/GATES/STATE/PLAYBOOK/BACKLOG):"
say "  cd \"$PROJ\" && bash \"$SELF\""
say "Check only, no writes:      bash \"$SELF\" --check \"$PROJ\""
say "Remove it:                  python3 \"$KIT/install.py\" --project \"$PROJ\" --uninstall"
say "                            (keeps your TASKS.md/STATE.md/GATES/PLAYBOOK/BACKLOG.md; --purge drops those too)"
exit 0
