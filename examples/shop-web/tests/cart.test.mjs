// node --test tests/
import test from "node:test";
import assert from "node:assert/strict";
import { PRODUCTS, findProduct } from "../js/products.mjs";
import {
  emptyCart, addLine, lineTotal, subtotal, discountFor, shippingFor, cartTotal, formatCents,
  DISCOUNT_THRESHOLD_CENTS, FREE_SHIPPING_CENTS, SHIPPING_CENTS,
} from "../js/cart.mjs";

const tee = findProduct("tee");       // 2400
const hoodie = findProduct("hoodie"); // 5800
const mug = findProduct("mug");       // 1500

test("line total multiplies price by quantity", () => {
  assert.equal(lineTotal({ priceCents: 2400, qty: 3 }), 7200);
});

test("subtotal sums lines", () => {
  const cart = emptyCart();
  addLine(cart, tee);
  addLine(cart, mug, 2);
  assert.equal(subtotal(cart), 2400 + 3000);
});

test("adding the same product twice merges the line", () => {
  const cart = emptyCart();
  addLine(cart, tee);
  addLine(cart, tee, 2);
  assert.equal(cart.lines.length, 1);
  assert.equal(cart.lines[0].qty, 3);
});

test("empty cart totals zero", () => {
  assert.equal(cartTotal(emptyCart()), 0);
});

test("no discount below the threshold", () => {
  assert.equal(discountFor(DISCOUNT_THRESHOLD_CENTS - 1), 0);
});

test("ten percent off at the threshold, rounded once", () => {
  assert.equal(discountFor(DISCOUNT_THRESHOLD_CENTS), 1000);
  assert.equal(discountFor(12345), 1235); // 1234.5 -> 1235, not 1234 or 1234.5000001
});

test("cart total applies discount before shipping", () => {
  const cart = emptyCart();
  addLine(cart, hoodie);
  addLine(cart, hoodie);
  assert.equal(subtotal(cart), 11600);
  assert.equal(cartTotal(cart), 11600 - 1160); // >= FREE_SHIPPING, so no shipping
});

test("shipping is added below free-shipping threshold", () => {
  assert.equal(shippingFor(FREE_SHIPPING_CENTS - 1), SHIPPING_CENTS);
  assert.equal(shippingFor(FREE_SHIPPING_CENTS), 0);
});

test("cannot add more than stock", () => {
  const cart = emptyCart();
  addLine(cart, hoodie, 3); // stock is 3
  assert.throws(() => addLine(cart, hoodie, 1), /stock/i);
});

test("rejects zero and negative quantity", () => {
  const cart = emptyCart();
  assert.throws(() => addLine(cart, tee, 0), /quantity/i);
  assert.throws(() => addLine(cart, tee, -2), /quantity/i);
});

test("rejects unknown product ids", () => {
  assert.equal(findProduct("nope"), undefined);
  assert.throws(() => addLine(emptyCart(), { id: "nope", name: "x", priceCents: 1, stock: 1 }), /unknown/i);
});

test("every catalog price is an integer number of cents", () => {
  for (const p of PRODUCTS) assert.equal(Number.isInteger(p.priceCents), true, p.id);
});

test("formatCents always shows two decimals", () => {
  assert.equal(formatCents(2400), "$24.00");
  assert.equal(formatCents(5), "$0.05");
});
