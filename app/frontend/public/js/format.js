// Formato en español de España.

const priceFormat = new Intl.NumberFormat("es-ES", {
  style: "currency",
  currency: "EUR",
  minimumFractionDigits: 2,
});
const numberFormat = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 1 });

/** 14.5 -> "14,50 €" */
export function price(value) {
  return priceFormat.format(value);
}

/** 13.5 -> "13,5 % vol." */
export function abv(value) {
  return `${numberFormat.format(value)} % vol.`;
}

/** 750 -> "75 cl" */
export function volume(ml) {
  return `${numberFormat.format(ml / 10)} cl`;
}

export const TYPE_LABELS = {
  tinto: "Tinto",
  blanco: "Blanco",
  rosado: "Rosado",
  espumoso: "Espumoso",
  generoso: "Generoso",
  dulce: "Dulce",
};

export const TYPE_PLURALS = {
  tinto: "Tintos",
  blanco: "Blancos",
  rosado: "Rosados",
  espumoso: "Espumosos",
  generoso: "Generosos",
  dulce: "Dulces",
};

export const AGING_LABELS = {
  joven: "Joven",
  roble: "Roble",
  crianza: "Crianza",
  reserva: "Reserva",
  "gran reserva": "Gran reserva",
  "crianza biológica": "Crianza biológica",
  "crianza oxidativa": "Crianza oxidativa",
  otro: "—",
};

/** Prefijo oficial de la denominación: D.O.Ca. Rioja, D.O.Q. Priorat, D.O. … */
export function doLabel(name) {
  if (name === "Rioja") return `D.O.Ca. ${name}`;
  if (name === "Priorat") return `D.O.Q. ${name}`;
  return `D.O. ${name}`;
}

export function capitalize(text) {
  return text ? text.charAt(0).toUpperCase() + text.slice(1) : text;
}

const MONTHS = [
  "enero", "febrero", "marzo", "abril", "mayo", "junio",
  "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
];

export function currentMonth() {
  return MONTHS[new Date().getMonth()];
}
