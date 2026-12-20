// Catalog data. One source of truth: the page renders from this, nothing is hardcoded in HTML.
// Money is always integer cents.
export const PRODUCTS = [
  { id: "tee",    name: "Heavyweight Tee",      priceCents: 2400, stock: 12, image: "assets/tee.svg",    alt: "Grey heavyweight t-shirt" },
  { id: "hoodie", name: "Fleece Hoodie",        priceCents: 5800, stock: 3,  image: "assets/hoodie.svg", alt: "Olive fleece hoodie" },
  { id: "cap",    name: "Canvas Cap",           priceCents: 1900, stock: 0,  image: "assets/cap.svg",    alt: "Black canvas cap" },
  { id: "mug",    name: "Stoneware Mug",        priceCents: 1500, stock: 40, image: "assets/mug.svg",    alt: "Cream stoneware mug" },
  { id: "tote",   name: "Box Tote",             priceCents: 2100, stock: 7,  image: "",                  alt: "" },
  { id: "socks",  name: "Ribbed Socks (2 pair)", priceCents: 1250, stock: 25, image: "assets/socks.svg",  alt: "Pair of grey ribbed socks" }
];

export const findProduct = (id) => PRODUCTS.find((p) => p.id === id);
