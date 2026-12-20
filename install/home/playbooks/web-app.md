# Playbook: web app (storefront, dashboard, SaaS)

## Stage ladder
Rounds should climb this order. Do not start a stage before the one below it is solid.
1. **Skeleton that runs.** One command starts it, one page renders, no console errors.
2. **Data model.** Product/catalog/order (or domain) objects defined once, in one module, with a
   documented shape. Everything renders from that data, nothing hardcoded in markup.
3. **Core read path.** List, detail, search/filter, empty state, loading state, error state.
4. **State and behavior.** Cart/selection/session logic in pure functions, separate from the DOM,
   covered by unit tests. This is where "the numbers are right" is decided.
5. **Write path.** Forms, validation, persistence (localStorage, API, or file), success and failure UI.
6. **Money and edge cases.** Totals, discounts, tax, rounding to cents, quantity limits, out-of-stock,
   duplicate submission, empty cart, refund/cancel. Round money to integers of cents, never floats.
7. **Accessibility and keyboard.** Labels on every input, focus visible, focus order, ARIA only where
   semantics are missing, alt text, color contrast, usable at 200% zoom.
8. **Responsive and performance.** Layout at 360/768/1440 px, no horizontal scroll, images sized,
   script deferred, first render under ~1s on a cold cache, no layout thrash.
9. **Observability and docs.** README with run/test/deploy, error boundaries or a global error log,
   seed data for a fresh clone.
10. **Polish.** Micro-interactions, empty-state copy, 404/500 pages, favicon, meta tags.

## Quality bars (non-negotiable, whatever the stack)
- One source of truth for data. No duplicated catalog entries between HTML and JS.
- Business logic (money, cart, validation) is testable without a browser. If it can only be checked by
  clicking, it is in the wrong place.
- The app renders correctly with JavaScript disabled for every page that is read-only content.
- No secrets in client code. No `innerHTML` with user input.
- Every user-visible string exists once.

## Verify ideas, strongest first
1. `node --test tests/` (or `pytest`) for pure logic: cart totals, discount rules, validation, filters.
2. A structure check script: every asset path resolves, every product in data renders, no dead links.
3. A headless browser check (Playwright) for the flow: add to cart, change quantity, checkout.
4. Manual screenshot at 3 widths.

## Common failure modes
- Building the pretty page before the data model, then rewriting both.
- Money as floats (`0.1 + 0.2` problems) instead of integer cents.
- Cart state duplicated in DOM and JS, drifting apart.
- Validating only in the UI, so the logic accepts garbage when tested directly.
- Tests that assert the markup changed rather than the behavior.
- "Looks done" pages that have no empty, loading, or error state.

## What the Director should demand per stage
- Stage 1-2: name the exact module and the exact shape of the object. Quote it.
- Stage 3: demand all three states (empty/loading/error), not just the happy path.
- Stage 4: demand the pure function signature and at least two tests, including one edge case.
- Stage 6: demand specific numbers (e.g. "10% off orders over 100.00, applied before tax, rounded once").
- Stage 7-8: demand a measurable check (axe scan, contrast ratio, viewport widths, script size).
