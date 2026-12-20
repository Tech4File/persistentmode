# Goal

Turn this static storefront into a shop that is correct with money, honest about stock, and usable
with a keyboard and a screen reader. The catalog, render layer, and unit tests already exist.

## Acceptance criteria
- [ ] `node --test tests/` passes, and `python3 scripts/check_site.py` passes. No test deleted or weakened.
- [ ] 10% discount applies at a subtotal of 100.00 or more, applied to the subtotal, **rounded once** to
      the cent, before shipping.
- [ ] Quantity cannot exceed `stock`; adding past stock throws an error the UI shows inline, not alert().
- [ ] Zero or negative quantity is rejected; unknown product ids are rejected.
- [ ] Sold-out products are not purchasable from the UI *and* from the cart logic (both layers).
- [ ] Cart persists across reloads in `localStorage`, with a versioned shape and a safe fallback when
      the stored data is invalid or from an older version.
- [ ] Every form control has a real `<label>`; the checkout form validates email and address and shows
      field-level errors; keyboard-only checkout is possible.
- [ ] Every catalog image has alt text (the tote is missing one).
- [ ] Empty cart, loading state while prices recalculate, and a failed checkout all have visible states.
- [ ] No `innerHTML` with user input; no secrets; no third-party dependencies added.
- [ ] README documents running, testing, and the money rules (integer cents, one rounding step).

## Money rules (do not change these)
- All amounts are integer cents. No floats in the data model. `formatCents` is the only formatter.
- `DISCOUNT_THRESHOLD_CENTS`, `DISCOUNT_RATE`, `SHIPPING_CENTS`, `FREE_SHIPPING_CENTS` in `js/cart.mjs`
  are the single source of truth. Do not duplicate these numbers anywhere else.

## Constraints
- Verify: `.persistent-mode/VERIFY_CMD`. Keep the stack: plain ES modules, no build step, no npm dependencies.
