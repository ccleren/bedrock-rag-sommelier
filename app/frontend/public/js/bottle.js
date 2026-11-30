// Botella ilustrada en SVG, generada a partir de la ficha (bottle.glass,
// bottle.capsule, name, vintage, do). Siempre con createElementNS, nunca innerHTML.

import { svg } from "./dom.js";
import { AGING_LABELS, doLabel } from "./format.js";

// Siluetas sobre un viewBox de 80 × 256 (base de la botella en y = 252).
const SHAPES = {
  // Bordelesa: hombros marcados. Tintos, blancos y rosados.
  bordeaux: {
    body: "M34 8 H46 V68 C46 88 66 94 66 112 V246 Q66 252 60 252 H20 Q14 252 14 246 V112 C14 94 34 88 34 68 Z",
    capsule: { x: 33, y: 0, width: 14, height: 22 },
    label: { x: 18, y: 146, width: 44, height: 66 },
  },
  // Cava: hombros caídos, más ancha, cápsula larga.
  cava: {
    body: "M34 8 H46 V52 C46 84 70 98 70 128 V246 Q70 252 63 252 H17 Q10 252 10 246 V128 C10 98 34 84 34 52 Z",
    capsule: { x: 31, y: 0, width: 18, height: 44 },
    label: { x: 15, y: 156, width: 50, height: 60 },
  },
  // Generosos y dulces: botella más baja.
  short: {
    body: "M35 66 H45 V104 C45 118 64 122 64 138 V246 Q64 252 58 252 H22 Q16 252 16 246 V138 C16 122 35 118 35 104 Z",
    capsule: { x: 34, y: 58, width: 12, height: 20 },
    label: { x: 20, y: 162, width: 40, height: 58 },
  },
};

function shapeFor(type) {
  if (type === "espumoso") return SHAPES.cava;
  if (type === "generoso" || type === "dulce") return SHAPES.short;
  return SHAPES.bordeaux;
}

/** Nombre sin la añada final, partido en un máximo de 2 líneas. */
function labelLines(name) {
  const words = name.replace(/\s+\d{4}$/, "").toUpperCase().split(/\s+/);
  const lines = [];
  for (const word of words) {
    const last = lines.at(-1);
    if (last !== undefined && (last + " " + word).length <= 11) {
      lines[lines.length - 1] = `${last} ${word}`;
    } else {
      lines.push(word);
    }
  }
  if (lines.length > 2) return [lines[0], lines.slice(1).join(" ")];
  return lines;
}

function secondLine(wine) {
  const aged = ["crianza", "reserva", "gran reserva"].includes(wine.aging);
  const main = aged ? AGING_LABELS[wine.aging] : wine.grapes[0];
  return wine.vintage ? `${main} · ${wine.vintage}` : main;
}

/**
 * @param {object} wine  tarjeta o ficha de vino
 * @param {{width?: number, height?: number, decorative?: boolean, detailed?: boolean}} opts
 */
export function bottle(wine, { width = 84, height = 270, decorative = false, detailed = true } = {}) {
  const shape = shapeFor(wine.type);
  const { glass, capsule } = wine.bottle;
  const lbl = shape.label;
  const cx = 40;

  const root = svg("svg", {
    width,
    height,
    viewBox: "0 0 80 256",
    class: "bottle",
    ...(decorative
      ? { "aria-hidden": "true", focusable: "false" }
      : { role: "img", "aria-label": `Botella de ${wine.name}` }),
  });

  root.append(
    svg("path", { d: shape.body, fill: glass }),
    // Brillo vertical del vidrio
    svg("rect", {
      x: lbl.x + 3,
      y: lbl.y - 30,
      width: 2.5,
      height: 120,
      fill: "#ffffff",
      "fill-opacity": "0.12",
    }),
    svg("rect", { ...shape.capsule, rx: 1.5, fill: capsule }),
    svg("rect", { ...lbl, fill: "#fbfaf7" }),
    svg("rect", { x: lbl.x + 3, y: lbl.y + 4, width: lbl.width - 6, height: 0.8, fill: capsule }),
  );

  if (detailed) {
    // Tamaño de letra que cabe en el ancho de la etiqueta (aprox. por nº de caracteres).
    const fit = (text, max, ratio) => Math.min(max, (lbl.width - 5) / (text.length * ratio)).toFixed(2);
    const second = secondLine(wine);
    const origin = doLabel(wine.do).toUpperCase();
    const lines = labelLines(wine.name);
    const longest = Math.max(...lines.map((l) => l.length));
    const size = Math.min(7.5, (lbl.width - 6) / (longest * 0.68));
    let y = lbl.y + (lines.length === 1 ? 24 : 18);
    for (const line of lines) {
      root.append(
        svg("text", {
          x: cx,
          y,
          "text-anchor": "middle",
          "font-family": "Fraunces, Georgia, serif",
          "font-size": size.toFixed(2),
          fill: "#1c1917",
        }, line),
      );
      y += size + 2;
    }
    root.append(
      svg("text", {
        x: cx,
        y: lbl.y + lbl.height - 24,
        "text-anchor": "middle",
        "font-family": "Fraunces, Georgia, serif",
        "font-size": fit(second, 4.6, 0.52),
        fill: "#57534e",
      }, second),
      svg("text", {
        x: cx,
        y: lbl.y + lbl.height - 9,
        "text-anchor": "middle",
        "font-family": "Inter, sans-serif",
        "font-size": fit(origin, 3.4, 0.78),
        "letter-spacing": "0.3",
        fill: "#57534e",
      }, origin),
    );
  }
  return root;
}
