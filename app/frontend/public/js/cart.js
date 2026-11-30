// Cesta de demostración: solo en memoria, sin pago ni pedidos.

import { bottle } from "./bottle.js";
import { openDialog, wireDialog } from "./components.js";
import { clear, h } from "./dom.js";
import { price } from "./format.js";

const FREE_SHIPPING = 60;
const items = new Map(); // id -> { wine, qty }

const dialog = document.getElementById("cart");
const body = document.getElementById("cart-body");
const counter = document.getElementById("cart-count");
const openButton = document.getElementById("cart-open");

function count() {
  let total = 0;
  for (const { qty } of items.values()) total += qty;
  return total;
}

function total() {
  let sum = 0;
  for (const { wine, qty } of items.values()) sum += wine.price_eur * qty;
  return sum;
}

function render() {
  counter.textContent = String(count());
  openButton.setAttribute("aria-label", `Abrir la cesta, ${count()} productos`);
  clear(body);

  if (items.size === 0) {
    body.append(h("p", { class: "empty" }, "Tu cesta está vacía."));
    return;
  }

  for (const { wine, qty } of items.values()) {
    body.append(
      h(
        "div",
        { class: "cart__item" },
        bottle(wine, { width: 22, height: 70, decorative: true, detailed: false }),
        h(
          "div",
          null,
          h(
            "a",
            {
              class: "cart__item-name",
              href: `#/vino/${encodeURIComponent(wine.id)}`,
              onClick: () => dialog.close(),
            },
            wine.name,
          ),
          h(
            "div",
            { class: "cart__qty" },
            h("button", { type: "button", "aria-label": `Quitar una botella de ${wine.name}`, onClick: () => change(wine.id, -1) }, "−"),
            h("output", { "aria-live": "polite", "aria-label": "Cantidad" }, String(qty)),
            h("button", { type: "button", "aria-label": `Añadir una botella de ${wine.name}`, onClick: () => change(wine.id, 1) }, "+"),
            h("button", { type: "button", class: "cart__remove", onClick: () => remove(wine.id) }, "Eliminar"),
          ),
        ),
        h("span", { class: "price" }, price(wine.price_eur * qty)),
      ),
    );
  }

  const sum = total();
  body.append(
    h("div", { class: "cart__total" }, h("span", null, "Total"), h("span", null, price(sum))),
    h(
      "p",
      { class: "cart__shipping" },
      sum >= FREE_SHIPPING
        ? "Envío gratis en península."
        : `Te faltan ${price(FREE_SHIPPING - sum)} para el envío gratis en península.`,
    ),
  );
}

function change(id, delta) {
  const item = items.get(id);
  if (!item) return;
  item.qty += delta;
  if (item.qty <= 0) items.delete(id);
  render();
}

function remove(id) {
  items.delete(id);
  render();
}

export function addToCart(wine, qty = 1) {
  const item = items.get(wine.id);
  if (item) item.qty += qty;
  else items.set(wine.id, { wine, qty });
  render();
}

export function initCart() {
  wireDialog(dialog);
  openButton.addEventListener("click", () => openDialog(dialog, openButton));
  render();
}
