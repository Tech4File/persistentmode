#!/usr/bin/env python3
"""Structural checks the unit tests cannot make. Exit 1 if anything fails."""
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
app = (ROOT / "js" / "app.mjs").read_text()
catalog = (ROOT / "js" / "products.mjs").read_text()

# 1. local assets referenced by the page exist
for attr in re.findall(r'(?:src|href)="([^"#:]+)"', html):
    check((ROOT / attr).exists(), f"asset exists: {attr}")

# 2. the page renders from data, not hardcoded markup
check("PRODUCTS" in app, "app.mjs renders from PRODUCTS")
check(not re.search(r'\$\d+\.\d\d', app), "no hardcoded prices in app.mjs")

# 3. catalog images have alt text
for pid, image, alt in re.findall(r'id:\s*"([^"]+)".*?image:\s*"([^"]*)".*?alt:\s*"([^"]*)"', catalog):
    if image:
        check(bool(alt.strip()), f'alt text for {pid}')

# 4. every form control has a label
for name in re.findall(r'<input[^>]*name="([^"]+)"', html):
    has_label = re.search(rf'<label[^>]*for="{name}"', html) or re.search(rf'aria-label="[^"]+"[^>]*name="{name}"', html)
    check(bool(has_label), f"input {name} has a label")

# 5. head metadata
check(bool(re.search(r'<meta name="description"', html)), "meta description present")
check(bool(re.search(r'<html lang="', html)), "html lang set")

# 6. no HTML injection through innerHTML
check("innerHTML" not in app, "app.mjs does not use innerHTML")

print(f"\n{len(fails)} failing check(s)")
sys.exit(1 if fails else 0)
