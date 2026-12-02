// Punto de entrada: verificación de edad, router por hash, buscador y paneles.

import { initCart } from "./cart.js";
import { initChat, keepChatContextFor } from "./chat.js";
import {
  homeView,
  notFoundView,
  pageView,
  pairingsView,
  regionsView,
  resetCatalog,
  wineView,
} from "./views.js";

const AGE_KEY = "envero-age-ok";
const view = document.getElementById("view");
const main = document.getElementById("contenido");

// --- Verificación de edad -------------------------------------------------------------

function storageGet(key) {
  try {
    return window.sessionStorage.getItem(key);
  } catch {
    return null;
  }
}

function storageSet(key, value) {
  try {
    window.sessionStorage.setItem(key, value);
  } catch {
    // Sin sessionStorage (modo privado, cookies bloqueadas…): se volverá a preguntar.
  }
}

function initAgeGate() {
  if (storageGet(AGE_KEY) === "yes") return;
  const gate = document.getElementById("age-gate");
  gate.addEventListener("cancel", (event) => event.preventDefault()); // Esc no lo salta
  document.getElementById("age-yes").addEventListener("click", () => {
    storageSet(AGE_KEY, "yes");
    gate.close();
    main.focus({ preventScroll: true });
  });
  document.getElementById("age-no").addEventListener("click", () => {
    document.getElementById("age-actions").hidden = true;
    const denied = document.getElementById("age-denied");
    denied.hidden = false;
    denied.setAttribute("tabindex", "-1");
    denied.focus();
  });
  gate.showModal();
  document.getElementById("age-yes").focus();
}

// --- Router -------------------------------------------------------------------------------

const NAV_TYPES = new Set(["tinto", "blanco", "rosado", "espumoso", "generoso", "dulce"]);
let firstRender = true;

function parseRoute() {
  const hash = decodeURIComponent(location.hash.replace(/^#\/?/, ""));
  const [section = "", param = ""] = hash.split("/");
  return { section, param };
}

function scrollToSection(id) {
  requestAnimationFrame(() => document.getElementById(id)?.scrollIntoView({ block: "start" }));
}

function markCurrentNav() {
  const current = location.hash || "#/";
  for (const link of document.querySelectorAll(".main-nav a")) {
    if (link.getAttribute("href") === current) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
}

function render() {
  const { section, param } = parseRoute();
  keepChatContextFor(section === "vino" ? param : null);
  let node;
  let target = null;

  switch (section) {
    case "":
      node = homeView();
      break;
    case "catalogo":
      if (param && NAV_TYPES.has(param)) resetCatalog({ type: param });
      node = homeView();
      target = "seleccion";
      break;
    case "vino":
      node = wineView(param);
      break;
    case "guia":
      node = pageView(param);
      break;
    case "regiones":
      node = regionsView();
      break;
    case "maridajes":
      node = pairingsView();
      break;
    default:
      node = notFoundView();
  }

  if (["", "catalogo"].includes(section)) document.title = "Envero · Vinos con criterio";
  view.replaceChildren(node);
  markCurrentNav();

  if (target) {
    scrollToSection(target);
  } else {
    window.scrollTo(0, 0);
  }
  // Tras navegar, el foco va al contenido para lectores de pantalla.
  if (!firstRender) main.focus({ preventScroll: true });
  firstRender = false;
}

// --- Buscador -------------------------------------------------------------------------------

function initSearch() {
  const toggle = document.getElementById("search-toggle");
  const bar = document.getElementById("search-bar");
  const input = document.getElementById("search-input");

  const setOpen = (open) => {
    bar.hidden = !open;
    toggle.setAttribute("aria-expanded", String(open));
    if (open) input.focus();
  };

  toggle.addEventListener("click", () => setOpen(bar.hidden));
  bar.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      setOpen(false);
      toggle.focus();
    }
  });
  bar.addEventListener("submit", (event) => {
    event.preventDefault();
    resetCatalog({ q: input.value.trim().slice(0, 100) });
    if (location.hash === "#/catalogo") render();
    else location.hash = "#/catalogo";
  });
}

// --- Arranque -------------------------------------------------------------------------------

initCart();
initChat();
initSearch();
window.addEventListener("hashchange", render);
render();
initAgeGate();
