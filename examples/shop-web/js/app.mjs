import { PRODUCTS } from "./products.mjs";
import { emptyCart, addLine, cartTotal, formatCents } from "./cart.mjs";

const cart = emptyCart();

function renderCatalog(root) {
  const grid = document.createElement("ul");
  grid.className = "grid";
  for (const product of PRODUCTS) {
    const li = document.createElement("li");
    li.className = "card";
    const name = document.createElement("h2");
    name.textContent = product.name;
    const price = document.createElement("p");
    price.className = "price";
    price.textContent = formatCents(product.priceCents);
    const img = product.image ? document.createElement("img") : null;
    if (img) {
      img.src = product.image;
      img.alt = product.alt; // empty for tote: needs alt text (see check_site.py)
      img.loading = "lazy";
    }
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = product.stock === 0 ? "Sold out" : "Add to cart";
    button.disabled = product.stock === 0;
    button.addEventListener("click", () => {
      addLine(cart, product);
      renderCart();
    });
    li.append(...[img, name, price, button].filter(Boolean));
    grid.append(li);
  }
  root.replaceChildren(grid);
}

function renderCart() {
  const out = document.querySelector("#cart-summary");
  if (!out) return;
  const lines = cart.lines.map((l) => `${l.name} x${l.qty}`).join(", ");
  out.textContent = cart.lines.length ? `${lines} — total ${formatCents(cartTotal(cart))}` : "Cart is empty";
}

renderCatalog(document.querySelector("#app"));
renderCart();
