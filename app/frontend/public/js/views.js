// Vistas de la tienda. Cada función devuelve un nodo listo para montar en #view.

import { api } from "./api.js";
import { bottle } from "./bottle.js";
import { addToCart } from "./cart.js";
import { ask, EXAMPLES, openChat } from "./chat.js";
import { photo, wineCard } from "./components.js";
import { clear, h } from "./dom.js";
import {
  abv,
  AGING_LABELS,
  capitalize,
  currentMonth,
  doLabel,
  price,
  TYPE_LABELS,
  TYPE_PLURALS,
  volume,
} from "./format.js";
import { renderMarkdown } from "./markdown.js";

// --- Ilustraciones (SVG propios, en img/illustrations/) ---------------------------

const HERO_PHOTO = {
  src: "/img/illustrations/envero.svg",
  alt: "Ilustración de un racimo de uva en envero, con granos verdes, rosados y morados",
  placeholder: "racimo en envero",
};

export const PAIRINGS = [
  {
    guide: "maridaje-arroces-y-marisco",
    title: "Arroces y marisco",
    text: "Blancos atlánticos y espumosos con buena acidez.",
    src: "/img/illustrations/arroces-marisco.svg",
    alt: "Ilustración de una paella de marisco junto a una copa de vino blanco",
    placeholder: "paella de marisco",
  },
  {
    guide: "maridaje-carnes-rojas",
    title: "Carnes a la brasa",
    text: "Tintos con cuerpo de Ribera, Toro o Priorat.",
    src: "/img/illustrations/carnes-brasa.svg",
    alt: "Ilustración de un chuletón a la brasa junto a una copa de vino tinto",
    placeholder: "chuletón a la brasa",
  },
  {
    guide: "maridaje-quesos",
    title: "Quesos",
    text: "Del fino al Pedro Ximénez, según el queso.",
    src: "/img/illustrations/quesos.svg",
    alt: "Ilustración de una tabla de quesos con nueces y uvas junto a una copa de generoso",
    placeholder: "tabla de quesos",
  },
  {
    guide: "maridaje-pescados",
    title: "Pescados y tapas",
    text: "Blancos frescos, finos y manzanillas.",
    src: "/img/illustrations/pescado-tapas.svg",
    alt: "Ilustración de boquerones, aceitunas y pan en una barra junto a una copita de fino",
    placeholder: "tapas en la barra",
  },
];

// --- Estado del catálogo (se conserva entre vistas) -----------------------------

const PRICE_RANGES = [
  { value: "", label: "Cualquier precio" },
  { value: "0-10", label: "Hasta 10 €" },
  { value: "10-20", label: "De 10 a 20 €" },
  { value: "20-30", label: "De 20 a 30 €" },
  { value: "30-", label: "Más de 30 €" },
];

const SORTS = [
  { value: "relevance", label: "Destacados" },
  { value: "price_asc", label: "Precio: de menor a mayor" },
  { value: "price_desc", label: "Precio: de mayor a menor" },
];

export const catalogState = { type: "", do: "", grape: "", price: "", sort: "relevance", q: "" };

export function resetCatalog(overrides = {}) {
  Object.assign(catalogState, { type: "", do: "", grape: "", price: "", sort: "relevance", q: "" }, overrides);
}

function queryParams() {
  const [min, max] = catalogState.price.split("-");
  return {
    type: catalogState.type,
    do: catalogState.do,
    grape: catalogState.grape,
    min_price: min || "",
    max_price: max || "",
    sort: catalogState.sort,
    q: catalogState.q,
  };
}

function loadError(message) {
  return h("p", { class: "load-error", role: "alert" }, message);
}

// --- Portada ----------------------------------------------------------------------

function heroSection() {
  return h(
    "section",
    { class: "container hero", "aria-labelledby": "hero-title" },
    h(
      "div",
      { class: "hero__text" },
      h("span", { class: "eyebrow" }, "Tienda de vinos · Selección mensual"),
      h("h1", { class: "hero__title", id: "hero-title" }, "Vinos elegidos uno a uno. Y un sumiller que te ayuda a acertar."),
      h("p", { class: "hero__lead" }, "Cuéntale qué vas a comer, con quién y cuánto quieres gastar. Te recomienda de nuestro catálogo y te explica por qué."),
      h(
        "div",
        { class: "hero__actions" },
        h("button", { type: "button", class: "button button--accent", onClick: (e) => openChat({ opener: e.currentTarget }) }, "Pregunta al sumiller"),
        h(
          "a",
          {
            class: "button button--outline",
            href: "#/catalogo",
            onClick: () => {
              resetCatalog();
              // Si ya estamos en #/catalogo no hay hashchange: se fuerza el repintado.
              if (location.hash === "#/catalogo") window.dispatchEvent(new HashChangeEvent("hashchange"));
            },
          },
          "Ver la selección",
        ),
      ),
    ),
    photo({ ...HERO_PHOTO, className: "hero__photo" }),
  );
}

function askSection() {
  const input = h("input", {
    id: "ask-input",
    type: "text",
    maxlength: "500",
    autocomplete: "off",
    placeholder: EXAMPLES[0],
  });
  const submit = (question, opener) => {
    const text = question.trim();
    if (!text) {
      input.focus();
      return;
    }
    input.value = "";
    openChat({ opener });
    ask(text);
  };
  return h(
    "section",
    { class: "container ask", id: "sumiller", "aria-labelledby": "ask-title" },
    h(
      "div",
      { class: "ask__box" },
      h(
        "div",
        { class: "ask__intro" },
        h("h2", { id: "ask-title" }, "¿Qué vas a comer hoy?"),
        h("p", null, "El sumiller de Envero recomienda solo vinos de nuestro catálogo y te dice de qué ficha sale cada dato."),
      ),
      h(
        "form",
        {
          class: "ask__form",
          onSubmit: (e) => {
            e.preventDefault();
            submit(input.value, input);
          },
        },
        h(
          "div",
          { class: "ask__row" },
          h("label", { class: "visually-hidden", for: "ask-input" }, "Pregunta al sumiller"),
          input,
          h("button", { type: "submit", class: "button button--dark" }, "Preguntar"),
        ),
        h(
          "div",
          { class: "ask__examples" },
          ["¿Crianza o reserva?", "Un blanco para regalar", "¿A qué temperatura sirvo un tinto?"].map((q) =>
            h("button", { type: "button", class: "chip", onClick: (e) => submit(q, e.currentTarget) }, q),
          ),
        ),
      ),
    ),
  );
}

function select(id, label, options, value, onChange) {
  const el = h(
    "select",
    { id, class: "field", onChange: (e) => onChange(e.target.value) },
    options.map((o) => h("option", { value: o.value, selected: o.value === value }, o.label)),
  );
  return [h("label", { class: "visually-hidden", for: id }, label), el];
}

function catalogSection() {
  const grid = h("div", { class: "grid", "aria-live": "polite", "aria-busy": "true" });
  const status = h("p", { class: "catalog-status" });
  const filters = h("div", { class: "filters is-collapsed", id: "filters" });
  const title = h("h2", { class: "section__title", id: "catalog-title" });
  const toggle = h(
    "button",
    {
      type: "button",
      class: "button button--outline filters__toggle",
      "aria-expanded": "false",
      "aria-controls": "filters",
      onClick: () => {
        const collapsed = filters.classList.toggle("is-collapsed");
        toggle.setAttribute("aria-expanded", String(!collapsed));
      },
    },
    "Filtros",
  );

  const refresh = async () => {
    title.textContent = catalogState.q
      ? `Resultados para «${catalogState.q}»`
      : catalogState.type
        ? TYPE_PLURALS[catalogState.type] || "La selección"
        : `La selección de ${currentMonth()}`;
    grid.setAttribute("aria-busy", "true");
    try {
      const wines = await api.wines(queryParams());
      clear(grid).append(...wines.map(wineCard));
      const active = Object.entries(catalogState).some(([k, v]) => k !== "sort" && v);
      status.replaceChildren(
        wines.length === 1 ? "1 vino" : `${wines.length} vinos`,
        active ? " · " : "",
        active
          ? h(
              "button",
              {
                type: "button",
                onClick: () => {
                  resetCatalog();
                  location.hash = "#/catalogo";
                  render();
                },
              },
              "Quitar filtros",
            )
          : "",
      );
      if (!wines.length) {
        grid.append(h("p", { class: "empty" }, "No hay vinos con esos filtros. Prueba a quitar alguno o pregunta al sumiller."));
      }
    } catch (error) {
      clear(grid).append(loadError(error.message));
      status.textContent = "";
    } finally {
      grid.setAttribute("aria-busy", "false");
    }
  };

  const render = async () => {
    clear(filters);
    let data = { types: [], dos: [], grapes: [] };
    try {
      data = await api.filters();
    } catch {
      // El catálogo mostrará el error; los filtros quedan con sus opciones por defecto.
    }
    const set = (key) => (value) => {
      catalogState[key] = value;
      refresh();
    };
    filters.append(
      ...select("f-tipo", "Tipo", [{ value: "", label: "Todos los tipos" }, ...data.types.map((t) => ({ value: t.value, label: `${TYPE_LABELS[t.value] || t.value} (${t.count})` }))], catalogState.type, set("type")),
      ...select("f-do", "Denominación de origen", [{ value: "", label: "Todas las D.O." }, ...data.dos.map((d) => ({ value: d.value, label: `${d.value} (${d.count})` }))], catalogState.do, set("do")),
      ...select("f-uva", "Uva", [{ value: "", label: "Todas las uvas" }, ...data.grapes.map((g) => ({ value: g.value, label: `${g.value} (${g.count})` }))], catalogState.grape, set("grape")),
      ...select("f-precio", "Precio", PRICE_RANGES, catalogState.price, set("price")),
      ...select("f-orden", "Ordenar", SORTS, catalogState.sort, set("sort")),
    );
    refresh();
  };
  render();

  return h(
    "section",
    { class: "container section", id: "seleccion", "aria-labelledby": "catalog-title" },
    h("div", { class: "section__head" }, title, toggle, filters),
    status,
    grid,
  );
}

function pairingCards(items = PAIRINGS) {
  return h(
    "div",
    { class: "pairing-grid" },
    items.map((p) =>
      h(
        "a",
        { class: "pairing-card", href: `#/guia/${p.guide}` },
        photo({ src: p.src, alt: p.alt, placeholder: p.placeholder }),
        h("strong", { class: "pairing-card__title" }, p.title),
        h("span", { class: "pairing-card__text" }, p.text),
      ),
    ),
  );
}

function pairingSection() {
  return h(
    "section",
    { class: "container section", id: "maridajes", "aria-labelledby": "pairing-title" },
    h(
      "div",
      { class: "section__head" },
      h("h2", { class: "section__title", id: "pairing-title" }, "Para qué lo vas a abrir"),
      h("a", { href: "#/maridajes" }, "Todas las guías de maridaje"),
    ),
    pairingCards(),
  );
}

export function homeView() {
  return h("div", null, heroSection(), askSection(), catalogSection(), pairingSection());
}

// --- Ficha de vino ------------------------------------------------------------------

export function wineView(id) {
  const root = h("div", { class: "container" }, h("p", { class: "empty" }, "Cargando la ficha…"));

  api
    .wine(id)
    .then((wine) => {
      document.title = `${wine.name} · Envero`;
      const added = h("p", { class: "wine__added", role: "status" });
      const spec = [
        ["Denominación", wine.subzone ? `${doLabel(wine.do)} · ${wine.subzone}` : doLabel(wine.do)],
        ["Uvas", wine.grapes.join(", ")],
        ["Añada", wine.vintage ? String(wine.vintage) : "Sin añada"],
        ["Crianza", AGING_LABELS[wine.aging] || capitalize(wine.aging)],
        ["Graduación", abv(wine.abv)],
        ["Temperatura de servicio", wine.serving_temp],
        ["Formato", volume(wine.volume_ml)],
      ];
      root.replaceChildren(
        h(
          "nav",
          { class: "breadcrumb", "aria-label": "Migas de pan" },
          h("a", { href: "#/catalogo" }, "Catálogo"),
          " / ",
          h("a", { href: `#/catalogo/${wine.type}` }, TYPE_PLURALS[wine.type] || wine.type),
          " / ",
          h("span", { "aria-current": "page" }, wine.name),
        ),
        h(
          "article",
          { class: "wine" },
          h("div", { class: "wine__visual" }, bottle(wine, { width: 150, height: 480 })),
          h(
            "div",
            { class: "wine__info" },
            h("span", { class: "eyebrow" }, `${TYPE_LABELS[wine.type]} · ${doLabel(wine.do)}`),
            h("h1", { class: "wine__title" }, wine.name),
            h("p", { class: "wine__winery" }, wine.winery),
            h(
              "div",
              { class: "wine__buy" },
              h("span", { class: "price" }, price(wine.price_eur)),
              h(
                "button",
                {
                  type: "button",
                  class: "button button--accent",
                  onClick: () => {
                    addToCart(wine);
                    added.textContent = `Añadido a la cesta: ${wine.name}.`;
                  },
                },
                "Añadir a la cesta",
              ),
              h(
                "button",
                {
                  type: "button",
                  class: "button button--outline",
                  onClick: (e) => openChat({ wine, opener: e.currentTarget }),
                },
                "Pregunta al sumiller sobre este vino",
              ),
              added,
            ),
            h(
              "table",
              { class: "spec-table" },
              h("caption", { class: "visually-hidden" }, "Ficha técnica"),
              h("tbody", null, spec.map(([k, v]) => h("tr", null, h("th", { scope: "row" }, k), h("td", null, v)))),
            ),
            h("div", { class: "prose" }, renderMarkdown(wine.body, { headingOffset: 1 })),
            h("p", null, h("a", { href: `#/guia/do-${slug(wine.do)}` }, `Conoce la ${doLabel(wine.do)}`)),
          ),
        ),
      );
    })
    .catch((error) => {
      root.replaceChildren(
        error.status === 404
          ? h("div", { class: "page" }, h("h1", null, "Vino no encontrado"), h("p", null, "Ese vino no está en nuestro catálogo. ", h("a", { href: "#/catalogo" }, "Ver la selección")))
          : loadError(error.message),
      );
    });

  return root;
}

function slug(text) {
  return text
    .normalize("NFKD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/jerez-xeres-sherry/, "jerez")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

// --- Guías y páginas de la tienda ------------------------------------------------------

export function pageView(id) {
  const root = h("div", { class: "container" }, h("p", { class: "empty" }, "Cargando…"));

  api
    .page(id)
    .then(async (page) => {
      document.title = `${page.title} · Envero`;
      const crumbs =
        page.doc_type === "store"
          ? [h("span", null, "La tienda")]
          : page.category === "denominacion"
            ? [h("a", { href: "#/regiones" }, "Regiones")]
            : page.category === "maridaje"
              ? [h("a", { href: "#/maridajes" }, "Maridajes")]
              : [h("a", { href: "#/regiones" }, "Guías")];
      const article = h("article", { class: "prose" }, renderMarkdown(page.body));
      root.replaceChildren(
        h("nav", { class: "breadcrumb", "aria-label": "Migas de pan" }, ...crumbs, " / ", h("span", { "aria-current": "page" }, page.title)),
        h("div", { class: "page" }, article),
      );
      if (page.category === "denominacion" && page.do) {
        try {
          const wines = await api.wines({ do: page.do });
          if (wines.length) {
            root.append(
              h(
                "section",
                { class: "section", "aria-labelledby": "do-wines" },
                h("h2", { class: "section__title", id: "do-wines" }, `Nuestros vinos de ${page.do}`),
                h("div", { class: "grid" }, wines.map(wineCard)),
              ),
            );
          }
        } catch {
          // La guía ya está pintada: si falla la lista de vinos no se muestra.
        }
      }
    })
    .catch((error) => {
      root.replaceChildren(
        error.status === 404
          ? h("div", { class: "page" }, h("h1", null, "Página no encontrada"), h("p", null, h("a", { href: "#/" }, "Volver a la portada")))
          : loadError(error.message),
      );
    });

  return root;
}

function linkList(pages) {
  return h(
    "ul",
    { class: "link-list" },
    pages.map((p) =>
      h("li", null, h("a", { href: `#/guia/${encodeURIComponent(p.id)}` }, h("strong", null, p.title), h("span", null, p.summary))),
    ),
  );
}

export function regionsView() {
  document.title = "Regiones y guías · Envero";
  const regions = h("div", null, h("p", { class: "empty" }, "Cargando…"));
  const guides = h("div");
  api
    .pages()
    .then((pages) => {
      regions.replaceChildren(linkList(pages.filter((p) => p.category === "denominacion")));
      guides.replaceChildren(
        linkList(pages.filter((p) => p.doc_type === "guide" && !["denominacion", "maridaje"].includes(p.category))),
      );
    })
    .catch((error) => regions.replaceChildren(loadError(error.message)));

  return h(
    "div",
    { class: "container" },
    h(
      "section",
      { class: "section", "aria-labelledby": "regions-title" },
      h("h1", { class: "section__title", id: "regions-title" }, "Regiones"),
      h("p", { class: "hero__lead" }, "Las denominaciones de origen de nuestro catálogo: dónde están, qué uvas cultivan y qué estilo de vino hacen."),
      regions,
    ),
    h(
      "section",
      { class: "section", "aria-labelledby": "guides-title" },
      h("h2", { class: "section__title", id: "guides-title" }, "Guías del vino"),
      guides,
    ),
  );
}

export function pairingsView() {
  document.title = "Maridajes · Envero";
  const list = h("div");
  api
    .pages()
    .then((pages) => list.replaceChildren(linkList(pages.filter((p) => p.category === "maridaje"))))
    .catch((error) => list.replaceChildren(loadError(error.message)));

  return h(
    "div",
    { class: "container" },
    h(
      "section",
      { class: "section", "aria-labelledby": "pairings-title" },
      h("h1", { class: "section__title", id: "pairings-title" }, "Maridajes"),
      h("p", { class: "hero__lead" }, "Ideas para acertar con el vino según el plato. Si tienes dudas, pregunta al sumiller."),
      pairingCards(),
    ),
    h("section", { class: "section", "aria-label": "Todas las guías de maridaje" }, list),
  );
}

export function notFoundView() {
  document.title = "Página no encontrada · Envero";
  return h(
    "div",
    { class: "container page" },
    h("h1", null, "Página no encontrada"),
    h("p", null, h("a", { href: "#/" }, "Volver a la portada")),
  );
}
