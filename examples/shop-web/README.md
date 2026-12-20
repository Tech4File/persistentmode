# shop-web (trial project)

A deliberately incomplete storefront for testing persistent mode. No build step, no dependencies.

```bash
python3 -m http.server 8000    # open http://localhost:8000
node --test tests/             # 7 pass, 6 fail: the failing ones are the work
python3 scripts/check_site.py  # 3 failing structure checks
```

## What exists
- `js/products.mjs` — catalog, integer cents, stock counts
- `js/cart.mjs` — pure cart logic; discount, stock limits, and validation are missing
- `js/app.mjs` — renders the catalog from data
- `tests/cart.test.mjs` — unit tests for the money and stock rules (some failing on purpose)
- `scripts/check_site.py` — structure checks: assets, alt text, labels, no innerHTML

## What is missing
Discount rounding, stock caps, quantity validation, `localStorage` persistence, labelled checkout inputs,
field-level validation, empty/loading/error states. Full criteria in `TASKS.md`.
