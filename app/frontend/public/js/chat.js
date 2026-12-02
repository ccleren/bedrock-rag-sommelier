// Panel del sumiller: conversación, tarjetas de vinos recomendados y fuentes.
// Todo el texto (pregunta y respuesta) se pinta con nodos de texto: un mensaje
// como <img src=x onerror=alert(1)> se muestra tal cual y nunca se ejecuta.

import { api } from "./api.js";
import { miniWine, openDialog, wireDialog } from "./components.js";
import { h } from "./dom.js";
import { renderMarkdown } from "./markdown.js";

const dialog = document.getElementById("chat");
const log = document.getElementById("chat-log");
const form = document.getElementById("chat-form");
const input = document.getElementById("chat-input");
const contextBar = document.getElementById("chat-context");
const sendButton = form.querySelector("button[type=submit]");

export const EXAMPLES = [
  "Arroz con bogavante para cuatro, menos de 25 € la botella",
  "¿Qué diferencia hay entre un crianza y un reserva?",
  "¿A qué temperatura guardo el vino en casa?",
];

let context = null; // { id, name } del vino desde el que se pregunta
let busy = false;

function scrollToEnd() {
  log.scrollTop = log.scrollHeight;
}

function closeOnNavigate() {
  // En móvil el panel ocupa toda la pantalla: al ir a una ficha, se cierra.
  if (window.matchMedia("(max-width: 640px)").matches) dialog.close();
}

function sourceLabel(source) {
  if (source.doc_type === "wine") return `Ficha · ${source.title}`;
  if (source.doc_type === "store") return `Tienda · ${source.title}`;
  return `Guía · ${source.title}`;
}

function sourceHref(source) {
  const id = encodeURIComponent(source.doc_id);
  return source.doc_type === "wine" ? `#/vino/${id}` : `#/guia/${id}`;
}

function renderWelcome() {
  log.append(
    h(
      "div",
      { class: "msg-bot msg-welcome" },
      h("p", null, "Hola, soy el sumiller de Envero. Cuéntame qué vas a comer, la ocasión o tu presupuesto y te recomiendo vinos de nuestro catálogo. También resuelvo dudas sobre uvas, crianzas, servicio o la tienda."),
      h(
        "div",
        { class: "ask__examples" },
        EXAMPLES.map((q) => h("button", { type: "button", class: "chip", onClick: () => ask(q) }, q)),
      ),
    ),
  );
}

function renderAnswer(data) {
  const block = h("div", { class: "msg-bot" });
  block.append(renderMarkdown(data.answer));
  for (const wine of data.wines || []) {
    block.append(miniWine(wine, { onClick: closeOnNavigate }));
  }
  if (data.sources && data.sources.length) {
    block.append(
      h(
        "div",
        { class: "sources" },
        h("span", { class: "sources__label" }, "Fuentes"),
        h(
          "div",
          { class: "sources__links" },
          data.sources.map((s) => h("a", { href: sourceHref(s), onClick: closeOnNavigate }, sourceLabel(s))),
        ),
      ),
    );
  }
  log.append(block);
}

function renderError(message) {
  log.append(h("div", { class: "msg-bot msg-bot--error", role: "status" }, message));
}

function renderContext() {
  if (!context) {
    contextBar.hidden = true;
    contextBar.replaceChildren();
    return;
  }
  contextBar.hidden = false;
  contextBar.replaceChildren(
    h("span", null, "Preguntas sobre ", h("strong", null, context.name)),
    h("button", { type: "button", onClick: () => setContext(null) }, "Quitar"),
  );
}

function setContext(wine) {
  context = wine ? { id: wine.id, name: wine.name } : null;
  renderContext();
}

// El contexto de un vino solo tiene sentido mientras se ve su ficha.
export function keepChatContextFor(wineId) {
  if (context && context.id !== wineId) setContext(null);
}

function setBusy(value) {
  busy = value;
  sendButton.disabled = value;
  input.setAttribute("aria-busy", String(value));
}

export async function ask(question) {
  const text = question.trim();
  if (!text || busy) return;

  log.append(h("div", { class: "msg-user" }, text));
  const typing = h(
    "div",
    { class: "typing", role: "status" },
    h("span", { class: "typing__dots", "aria-hidden": "true" }, h("span"), h("span"), h("span")),
    "El sumiller está escribiendo…",
  );
  log.append(typing);
  scrollToEnd();
  setBusy(true);

  try {
    const data = await api.chat(text, context && context.id);
    typing.remove();
    renderAnswer(data);
  } catch (error) {
    typing.remove();
    renderError(error.message || "Algo ha fallado. Inténtalo de nuevo.");
  } finally {
    setBusy(false);
    scrollToEnd();
    input.focus();
  }
}

/**
 * Abre el panel. Opciones: question (se envía al abrir) y wine (contexto de ficha).
 */
export function openChat({ question = "", wine, opener } = {}) {
  if (wine !== undefined) setContext(wine);
  openDialog(dialog, opener);
  input.focus();
  if (question) ask(question);
  scrollToEnd();
}

export function initChat() {
  wireDialog(dialog);
  renderWelcome();
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const text = input.value;
    input.value = "";
    ask(text);
  });
  document.getElementById("chat-fab").addEventListener("click", (event) =>
    openChat({ opener: event.currentTarget }),
  );
}
