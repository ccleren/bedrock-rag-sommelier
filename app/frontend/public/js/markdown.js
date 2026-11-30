// Renderizador Markdown mínimo y seguro: crea nodos con textContent, nunca HTML.
// Admite: encabezados (#, ##, ###), párrafos, listas (- y 1.), negrita (**),
// cursiva (*), citas (>) y tablas simples (| a | b |), que usan las guías.

import { h } from "./dom.js";

/** Texto en línea con **negrita** y *cursiva*. Devuelve una lista de nodos. */
export function inline(text) {
  const nodes = [];
  const pattern = /\*\*(.+?)\*\*|\*(?!\s)(.+?)\*/g;
  let last = 0;
  let match;
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > last) nodes.push(document.createTextNode(text.slice(last, match.index)));
    nodes.push(match[1] !== undefined ? h("strong", null, match[1]) : h("em", null, match[2]));
    last = pattern.lastIndex;
  }
  if (last < text.length) nodes.push(document.createTextNode(text.slice(last)));
  return nodes;
}

const isTableRow = (line) => /^\s*\|.*\|\s*$/.test(line);
const isTableDivider = (line) => /^\s*\|(\s*:?-{3,}:?\s*\|)+\s*$/.test(line);
const cells = (line) =>
  line.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());

/**
 * @param {string} source  Markdown
 * @param {{headingOffset?: number}} opts  desplaza los niveles (# -> h2 si offset = 1)
 * @returns {DocumentFragment}
 */
export function renderMarkdown(source, { headingOffset = 0 } = {}) {
  const fragment = document.createDocumentFragment();
  const lines = String(source).replace(/\r\n?/g, "\n").split("\n");
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];

    if (!line.trim()) {
      i += 1;
      continue;
    }

    const heading = /^(#{1,3})\s+(.*)$/.exec(line);
    if (heading) {
      const level = Math.min(6, heading[1].length + headingOffset);
      fragment.append(h(`h${level}`, null, inline(heading[2].trim())));
      i += 1;
      continue;
    }

    if (isTableRow(line) && i + 1 < lines.length && isTableDivider(lines[i + 1])) {
      const head = cells(line);
      i += 2;
      const rows = [];
      while (i < lines.length && isTableRow(lines[i])) {
        rows.push(cells(lines[i]));
        i += 1;
      }
      fragment.append(
        h(
          "div",
          { class: "table-wrap" },
          h(
            "table",
            null,
            h("thead", null, h("tr", null, head.map((c) => h("th", { scope: "col" }, inline(c))))),
            h("tbody", null, rows.map((r) => h("tr", null, r.map((c) => h("td", null, inline(c)))))),
          ),
        ),
      );
      continue;
    }

    if (/^\s*>/.test(line)) {
      const quote = [];
      while (i < lines.length && /^\s*>/.test(lines[i])) {
        quote.push(lines[i].replace(/^\s*>\s?/, ""));
        i += 1;
      }
      fragment.append(h("blockquote", null, renderMarkdown(quote.join("\n"))));
      continue;
    }

    const listMatch = /^\s*([-*]|\d+\.)\s+/.exec(line);
    if (listMatch) {
      const ordered = /\d/.test(listMatch[1]);
      const list = h(ordered ? "ol" : "ul");
      while (i < lines.length) {
        const item = /^\s*([-*]|\d+\.)\s+(.*)$/.exec(lines[i]);
        if (!item || /\d/.test(item[1]) !== ordered) break;
        list.append(h("li", null, inline(item[2])));
        i += 1;
      }
      fragment.append(list);
      continue;
    }

    // Párrafo: líneas seguidas hasta una vacía o un bloque distinto.
    const paragraph = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !/^(#{1,3})\s/.test(lines[i]) &&
      !/^\s*([-*]|\d+\.)\s+/.test(lines[i]) &&
      !/^\s*>/.test(lines[i]) &&
      !isTableRow(lines[i])
    ) {
      paragraph.push(lines[i].trim());
      i += 1;
    }
    const p = h("p");
    paragraph.forEach((text, index) => {
      if (index > 0) p.append(h("br"));
      p.append(...inline(text));
    });
    fragment.append(p);
  }
  return fragment;
}
