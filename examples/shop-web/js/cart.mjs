// Cart logic. Pure functions only: no DOM, no globals, so it can be unit tested.
// Money is integer cents everywhere.

export const FREE_SHIPPING_CENTS = 5000;
export const SHIPPING_CENTS = 500;
export const DISCOUNT_THRESHOLD_CENTS = 10000; // 10% off at or above 100.00
export const DISCOUNT_RATE = 0.1;

export function emptyCart() {
  return { lines: [] };
}

export function addLine(cart, product, qty = 1) {
  const existing = cart.lines.find((l) => l.id === product.id);
  if (existing) {
    existing.qty += qty;
  } else {
    cart.lines.push({ id: product.id, name: product.name, priceCents: product.priceCents, qty });
  }
  return cart;
}

export function lineTotal(line) {
  return line.priceCents * line.qty;
}

export function subtotal(cart) {
  return cart.lines.reduce((sum, line) => sum + lineTotal(line), 0);
}

// TODO: 10% off when the subtotal reaches DISCOUNT_THRESHOLD_CENTS, rounded once, to the cent.
export function discountFor(subtotalCents) {
  return 0;
}

export function shippingFor(subtotalCents) {
  return subtotalCents >= FREE_SHIPPING_CENTS ? 0 : SHIPPING_CENTS;
}

export function cartTotal(cart) {
  const sub = subtotal(cart);
  return sub - discountFor(sub) + shippingFor(sub);
}

export function formatCents(cents) {
  return "$" + (cents / 100).toFixed(2);
}
