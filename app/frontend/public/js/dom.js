// Creación segura de nodos. NUNCA se usa innerHTML con datos dinámicos:
// el texto entra siempre como nodos de texto (textContent).

const SVG_NS = "http://www.w3.org/2000/svg";

function append(parent, children) {
  for (const child of children.flat(Infinity)) {
    if (child === null || child === undefined || child === false) continue;
    parent.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
}

function applyAttrs(el, attrs) {
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") {
      el.setAttribute("class", value); // className es de solo lectura en SVG
    } else if (key === "dataset") {
      Object.assign(el.dataset, value);
    } else if (key.startsWith("on") && typeof value === "function") {
      el.addEventListener(key.slice(2).toLowerCase(), value);
    } else if (key === "style") {
      throw new Error("Usa clases CSS: la CSP no permite atributos style");
    } else {
      el.setAttribute(key, value === true ? "" : String(value));
    }
  }
}

/** h("a", { href: "#/" }, "texto", otroNodo) */
export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  applyAttrs(el, attrs);
  append(el, children);
  return el;
}

/** Igual que h() pero en el espacio de nombres SVG. */
export function svg(tag, attrs, ...children) {
  const el = document.createElementNS(SVG_NS, tag);
  applyAttrs(el, attrs);
  append(el, children);
  return el;
}

export function clear(el) {
  el.replaceChildren();
  return el;
}

/** Icono SVG de trazo fino a partir de una lista de paths. */
export function icon(paths, size = 18) {
  return svg(
    "svg",
    {
      width: size,
      height: size,
      viewBox: "0 0 24 24",
      fill: "none",
      stroke: "currentColor",
      "stroke-width": "1.8",
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
      "aria-hidden": "true",
    },
    paths.map((d) => svg("path", { d })),
  );
}

export const ICONS = {
  camera: ["M3 8h4l2-3h6l2 3h4v12H3z", "M12 17a4 4 0 1 0 0-8 4 4 0 0 0 0 8z"],
  bag: ["M6 7h12l-1 13H7z", "M9 7V5a3 3 0 0 1 6 0v2"],
  glass: ["M8 2h8l-1 8a3 3 0 0 1-6 0z", "M12 13v8M8 21h8"],
};
