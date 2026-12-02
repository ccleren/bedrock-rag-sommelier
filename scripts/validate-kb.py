#!/usr/bin/env python3
"""Valida la base de conocimiento de Envero y genera los metadatos para Bedrock.

Uso:
    python scripts/validate-kb.py                  # valida y comprueba que los sidecars están al día
    python scripts/validate-kb.py --write-metadata # valida y (re)genera los *.md.metadata.json
    python scripts/validate-kb.py --kb-dir otra/ruta
    python scripts/validate-kb.py --build-dir DIR  # además, prepara en DIR lo que se sube a S3

Comprueba:
  - front matter YAML presente y bien formado;
  - ids únicos y coincidentes con el nombre del fichero;
  - doc_type coherente con la carpeta (wines/ -> wine, guides/ -> guide, store/ -> store);
  - campos obligatorios por tipo;
  - valores permitidos de `type` y `aging`, precio > 0, colores de botella en hexadecimal;
  - que `do` pertenezca al listado de denominaciones conocido.

Los sidecars solo llevan valores string/number: S3 Vectors + Bedrock Knowledge Bases
no admiten listas en los metadatos.

Sale con código 1 si hay errores.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

FOLDER_DOC_TYPE = {"wines": "wine", "guides": "guide", "store": "store"}

WINE_TYPES = {"tinto", "blanco", "rosado", "espumoso", "generoso", "dulce"}

AGING_VALUES = {
    "joven",
    "roble",
    "crianza",
    "reserva",
    "gran reserva",
    "crianza biológica",
    "crianza oxidativa",
    "otro",
}

GUIDE_CATEGORIES = {
    "denominacion",
    "uvas",
    "elaboracion",
    "envejecimiento",
    "jerez",
    "espumosos",
    "servicio",
    "conservacion",
    "maridaje",
    "glosario",
}

# Nombres oficiales de denominaciones españolas (D.O., D.O.Ca./D.O.Q. y algunas
# D.O.P. de vino). No es exhaustivo: añade aquí la denominación de un vino nuevo.
KNOWN_DOS = {
    "Alella",
    "Alicante",
    "Arlanza",
    "Bierzo",
    "Binissalem",
    "Bullas",
    "Calatayud",
    "Campo de Borja",
    "Cariñena",
    "Cava",
    "Cigales",
    "Conca de Barberà",
    "Condado de Huelva",
    "Costers del Segre",
    "Empordà",
    "Getariako Txakolina",
    "Jerez-Xérès-Sherry",
    "Jumilla",
    "La Mancha",
    "Málaga",
    "Manchuela",
    "Manzanilla-Sanlúcar de Barrameda",
    "Monterrei",
    "Montilla-Moriles",
    "Montsant",
    "Navarra",
    "Penedès",
    "Pla de Bages",
    "Priorat",
    "Rías Baixas",
    "Ribeira Sacra",
    "Ribeiro",
    "Ribera del Duero",
    "Ribera del Guadiana",
    "Rioja",
    "Rueda",
    "Sierras de Málaga",
    "Somontano",
    "Tierra de León",
    "Toro",
    "Utiel-Requena",
    "Valdeorras",
    "Valdepeñas",
    "Valencia",
    "Yecla",
}

REQUIRED_FIELDS = {
    "wine": [
        "id",
        "doc_type",
        "name",
        "winery",
        "type",
        "do",
        "grapes",
        "vintage",
        "aging",
        "abv",
        "volume_ml",
        "price_eur",
        "serving_temp",
        "style_tags",
        "pairing_tags",
        "bottle",
        "updated",
    ],
    "guide": ["id", "doc_type", "title", "category", "summary", "updated"],
    "store": ["id", "doc_type", "title", "summary", "updated"],
}

HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.DOTALL)


@dataclass
class Document:
    path: Path
    meta: dict
    body: str


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)

    def add(self, path: Path, message: str) -> None:
        self.errors.append(f"{path.as_posix()}: {message}")


def parse_document(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    match = FRONT_MATTER.match(text)
    if not match:
        raise ValueError("falta el front matter YAML (bloque entre '---')")
    meta = yaml.safe_load(match.group(1))
    if not isinstance(meta, dict):
        raise ValueError("el front matter no es un diccionario YAML")
    return meta, match.group(2)


def is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def validate_wine(doc: Document, report: Report) -> None:
    m, p = doc.meta, doc.path
    if m.get("type") not in WINE_TYPES:
        report.add(p, f"type '{m.get('type')}' no permitido; usa uno de {sorted(WINE_TYPES)}")
    if m.get("aging") not in AGING_VALUES:
        report.add(p, f"aging '{m.get('aging')}' no permitido; usa uno de {sorted(AGING_VALUES)}")
    if m.get("do") not in KNOWN_DOS:
        report.add(p, f"do '{m.get('do')}' no está en el listado de denominaciones del script")
    price = m.get("price_eur")
    if not is_number(price) or price <= 0:
        report.add(p, f"price_eur debe ser un número > 0 (es {price!r})")
    abv = m.get("abv")
    if not is_number(abv) or not 5 <= abv <= 23:
        report.add(p, f"abv fuera de rango plausible (5–23): {abv!r}")
    volume = m.get("volume_ml")
    if not isinstance(volume, int) or volume <= 0:
        report.add(p, f"volume_ml debe ser un entero > 0 (es {volume!r})")
    vintage = m.get("vintage")
    if vintage is not None and (not isinstance(vintage, int) or not 1900 <= vintage <= 2100):
        report.add(p, f"vintage debe ser un año o null (es {vintage!r})")
    for list_field in ("grapes", "style_tags", "pairing_tags"):
        value = m.get(list_field)
        if not isinstance(value, list) or not value or not all(isinstance(v, str) for v in value):
            report.add(p, f"{list_field} debe ser una lista no vacía de textos")
    bottle = m.get("bottle")
    if not isinstance(bottle, dict):
        report.add(p, "bottle debe tener 'glass' y 'capsule'")
    else:
        for key in ("glass", "capsule"):
            if not HEX_COLOR.match(str(bottle.get(key, ""))):
                report.add(p, f"bottle.{key} debe ser un color '#rrggbb'")


def validate_guide(doc: Document, report: Report) -> None:
    m = doc.meta
    if m.get("category") not in GUIDE_CATEGORIES:
        report.add(doc.path, f"category '{m.get('category')}' no permitida")
    if m.get("category") == "denominacion" and m.get("do") not in KNOWN_DOS:
        report.add(doc.path, f"guía de denominación con do '{m.get('do')}' desconocida")


def load_documents(kb_dir: Path, report: Report) -> list[Document]:
    docs: list[Document] = []
    for folder, expected_type in FOLDER_DOC_TYPE.items():
        base = kb_dir / folder
        if not base.is_dir():
            report.add(base, "no existe la carpeta")
            continue
        for path in sorted(base.glob("*.md")):
            try:
                meta, body = parse_document(path)
            except (ValueError, yaml.YAMLError) as exc:
                report.add(path, str(exc))
                continue
            doc = Document(path=path, meta=meta, body=body)
            if meta.get("doc_type") != expected_type:
                report.add(
                    path,
                    f"doc_type '{meta.get('doc_type')}' no corresponde a la carpeta "
                    f"{folder}/ (debería ser '{expected_type}')",
                )
                continue
            docs.append(doc)
    return docs


def validate(docs: list[Document], report: Report) -> None:
    seen: dict[str, Path] = {}
    for doc in docs:
        m, p = doc.meta, doc.path
        doc_type = m["doc_type"]
        missing = [f for f in REQUIRED_FIELDS[doc_type] if f not in m]
        if missing:
            report.add(p, f"faltan campos obligatorios: {', '.join(missing)}")
            continue
        doc_id = m["id"]
        if not isinstance(doc_id, str) or not ID_PATTERN.match(doc_id):
            report.add(p, f"id '{doc_id}' no válido (minúsculas, números y guiones)")
        elif doc_id != p.stem:
            report.add(p, f"id '{doc_id}' no coincide con el nombre del fichero '{p.stem}'")
        if doc_id in seen:
            report.add(p, f"id '{doc_id}' duplicado (también en {seen[doc_id].as_posix()})")
        else:
            seen[doc_id] = p
        if not isinstance(m.get("updated"), dt.date):
            report.add(p, "updated debe ser una fecha AAAA-MM-DD")
        if not doc.body.strip():
            report.add(p, "el documento no tiene cuerpo")
        if doc_type == "wine":
            validate_wine(doc, report)
        elif doc_type == "guide":
            validate_guide(doc, report)


def title_of(meta: dict) -> str:
    return str(meta.get("name") if meta["doc_type"] == "wine" else meta.get("title"))


def metadata_for(doc: Document) -> dict:
    """Sidecar para Bedrock: solo strings y números."""
    return {
        "metadataAttributes": {
            "doc_id": doc.meta["id"],
            "doc_type": doc.meta["doc_type"],
            "title": title_of(doc.meta),
        }
    }


def sidecar_path(md_path: Path) -> Path:
    return md_path.with_name(md_path.name + ".metadata.json")


def render_sidecar(doc: Document) -> str:
    return json.dumps(metadata_for(doc), ensure_ascii=False, indent=2) + "\n"


def sync_sidecars(kb_dir: Path, docs: list[Document], write: bool, report: Report) -> int:
    expected = {sidecar_path(d.path): render_sidecar(d) for d in docs}
    changed = 0
    for path, content in expected.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        if write:
            path.write_text(content, encoding="utf-8", newline="\n")
            changed += 1
        else:
            report.add(path, "sidecar ausente o desactualizado (ejecuta con --write-metadata)")
    for folder in FOLDER_DOC_TYPE:
        for orphan in (kb_dir / folder).glob("*.metadata.json"):
            if orphan not in expected:
                if write:
                    orphan.unlink()
                    changed += 1
                else:
                    report.add(orphan, "sidecar huérfano (su .md no existe o no es válido)")
    return changed


def euros(value: float) -> str:
    return f"{value:.2f}".replace(".", ",") + " €"


def render_for_kb(doc: Document) -> str:
    """Texto que se indexa: sin el YAML y con un resumen en lenguaje natural delante.

    El front matter (colores, listas, fechas) empeora los embeddings; el resumen
    pone juntos el nombre, el precio y el maridaje, que es lo que se busca.
    """
    m = doc.meta
    if m["doc_type"] == "wine":
        origin = f"D.O. {m['do']}" + (f" ({m['subzone']})" if m.get("subzone") else "")
        vintage = f", añada {m['vintage']}" if m.get("vintage") else ""
        summary = (
            f"{m['name']} es un vino {m['type']} ({m['aging']}) de {m['winery']}, {origin}, "
            f"elaborado con {', '.join(m['grapes'])}{vintage}. "
            f"Precio: {euros(m['price_eur'])} la botella de {m['volume_ml']} ml. "
            f"Graduación: {str(m['abv']).replace('.', ',')} %. Servicio: {m['serving_temp']}. "
            f"Estilo: {', '.join(m['style_tags'])}. Marida con: {', '.join(m['pairing_tags'])}."
        )
        return f"# {m['name']}\n\n{summary}\n\n{doc.body.strip()}\n"
    return f"{m['title']}. {m['summary']}\n\n{doc.body.strip()}\n"


def build_kb(build_dir: Path, docs: list[Document]) -> None:
    for doc in docs:
        folder = doc.path.parent.name
        target = build_dir / folder / doc.path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render_for_kb(doc), encoding="utf-8", newline="\n")
        sidecar_path(target).write_text(render_sidecar(doc), encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--kb-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "knowledge-base",
        help="carpeta de la base de conocimiento (por defecto ./knowledge-base)",
    )
    parser.add_argument(
        "--write-metadata",
        action="store_true",
        help="genera o actualiza los *.md.metadata.json y borra los huérfanos",
    )
    parser.add_argument(
        "--build-dir",
        type=Path,
        help="escribe en esta carpeta la versión que se indexa (sin YAML, con resumen) y sus sidecars",
    )
    args = parser.parse_args(argv)

    report = Report()
    docs = load_documents(args.kb_dir, report)
    validate(docs, report)

    if report.errors:
        print(f"✗ {len(report.errors)} error(es) en la base de conocimiento:", file=sys.stderr)
        for error in report.errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    changed = sync_sidecars(args.kb_dir, docs, args.write_metadata, report)
    if report.errors:
        print(f"✗ {len(report.errors)} problema(s) con los metadatos:", file=sys.stderr)
        for error in report.errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    counts = {t: sum(1 for d in docs if d.meta["doc_type"] == t) for t in REQUIRED_FIELDS}
    print(
        f"✓ Base de conocimiento válida: {counts['wine']} vinos, "
        f"{counts['guide']} guías, {counts['store']} páginas de tienda."
    )
    if args.write_metadata:
        print(f"  Metadatos: {changed} fichero(s) escritos o eliminados.")
    if args.build_dir:
        build_kb(args.build_dir, docs)
        print(f"  Versión para la Knowledge Base en {args.build_dir}")
    return 0


if __name__ == "__main__":
    # En Windows la salida redirigida usa cp1252 y no admite ✓/✗.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main())
