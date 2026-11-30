// Piezas de interfaz reutilizadas en varias vistas.

import { bottle } from "./bottle.js";
import { h, icon, ICONS } from "./dom.js";
import { capitalize, doLabel, price, TYPE_LABELS } from "./format.js";

/** Tarjeta de vino de la rejilla del catálogo. */
export function wineCard(wine) {
  const notes = capitalize(wine.style_tags.slice(0, 2).join(", "));
  return h(
    "a",
    { class: "wine-card", href: `#/vino/${encodeURIComponent(wine.id)}` },
    h(
      "div",
      { class: "wine-card__visual" },
      h("span", { class: "wine-card__type" }, TYPE_LABELS[wine.type] || wine.type),
      bottle(wine),
    ),
    h("span", { class: "wine-card__meta" }, `${wine.winery} · ${doLabel(wine.do)}`),
    h("strong", { class: "wine-card__name" }, wine.name),
    h("span", { class: "wine-card__notes" }, `${wine.grapes.join(", ")} · ${notes}`),
    h("span", { class: "price" }, price(wine.price_eur)),
  );
}

/** Tarjeta pequeña (chat y cesta). */
export function miniWine(wine, { onClick } = {}) {
  return h(
    "a",
    {
      class: "mini-wine",
      href: `#/vino/${encodeURIComponent(wine.id)}`,
      onClick,
    },
    h("div", { class: "mini-wine__bottle" }, bottle(wine, { width: 24, height: 76, decorative: true, detailed: false })),
    h(
      "div",
      { class: "mini-wine__text" },
      h("strong", { class: "mini-wine__name" }, wine.name),
      h("span", { class: "mini-wine__meta" }, `${wine.grapes.join(", ")} · ${doLabel(wine.do)}`),
      h("span", { class: "mini-wine__price" }, price(wine.price_eur)),
    ),
  );
}

/**
 * Foto de Unsplash con placeholder neutro mientras el fichero no exista.
 * El evento error se engancha por JS (la CSP no permite onerror inline).
 */
export function photo({ src, alt, placeholder, className = "" }) {
  const img = h("img", { src, alt, loading: "lazy", decoding: "async" });
  const figure = h(
    "figure",
    { class: `photo ${className}`.trim() },
    img,
    h("figcaption", { class: "photo__placeholder" }, icon(ICONS.camera, 16), `Foto · ${placeholder}`),
  );
  const markMissing = () => figure.classList.add("is-missing");
  img.addEventListener("error", markMissing, { once: true });
  if (img.complete && img.naturalWidth === 0) markMissing();
  return figure;
}

/** Abre un <dialog> como modal y devuelve el foco al cerrarlo. */
export function openDialog(dialog, opener = document.activeElement) {
  if (dialog.open) return;
  dialog.showModal();
  dialog.addEventListener(
    "close",
    () => {
      if (opener && typeof opener.focus === "function" && document.contains(opener)) {
        opener.focus();
      }
    },
    { once: true },
  );
}

/** Cierra el diálogo con los botones [data-close] y al pulsar fuera (backdrop). */
export function wireDialog(dialog) {
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog || event.target.closest("[data-close]")) dialog.close();
  });
}
