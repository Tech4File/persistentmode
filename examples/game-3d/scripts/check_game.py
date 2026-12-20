#!/usr/bin/env python3
"""Structural checks for the browser game. Exit 1 if anything fails."""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
fails = []


def check(ok, message):
    print(("  ok   " if ok else "  FAIL ") + message)
    if not ok:
        fails.append(message)


html = (ROOT / "index.html").read_text()
main = (ROOT / "src" / "main.mjs").read_text()
phys = (ROOT / "src" / "physics.mjs").read_text()
level = (ROOT / "src" / "level.mjs").read_text()
readme = (ROOT / "README.md").read_text() if (ROOT / "README.md").exists() else ""

check("<canvas" in html, "index.html has a canvas")
check("importmap" in html, "import map present")
check(bool(re.search(r"three@\d+\.\d+\.\d+", html)), "three.js version pinned, not floating")

for f in (ROOT / "src").glob("*.mjs"):
    for spec in re.findall(r'from\s+"(\./[^"]+)"', f.read_text()):
        check((f.parent / spec).resolve().exists(), f"{f.name} import resolves: {spec}")

for bad in ("document", "window", "THREE", "requestAnimationFrame"):
    check(bad not in phys, f"physics.mjs does not touch {bad}")

check("GRAVITY" in phys and "JUMP_VELOCITY" in phys and "MOVE_SPEED" in phys, "tuning constants named")
check(not re.search(r"\b(2400|820|260)\b", main), "no magic numbers duplicated in main.mjs")
check("solids" in level and "coins" in level, "level data separated from render code")
check((ROOT / "vendor").is_dir(), "vendor/ exists for an offline three.js copy")
check("controls" in readme.lower(), "README documents the controls")
check("localhost" not in html and "file://" not in html, "no localhost or file:// paths in index.html")

print(f"\n{len(fails)} failing check(s)")
sys.exit(1 if fails else 0)
