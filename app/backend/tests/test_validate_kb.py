"""Tests de scripts/validate-kb.py (se carga por ruta porque el nombre lleva guion)."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "validate-kb.py"


@pytest.fixture(scope="module")
def validate_kb():
    spec = importlib.util.spec_from_file_location("validate_kb", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["validate_kb"] = module  # las dataclasses lo necesitan al definirse
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop("validate_kb", None)


WINE = """---
id: {id}
doc_type: wine
name: Vino de prueba
winery: Bodega de prueba
type: tinto
do: {do}
grapes: [Tempranillo]
vintage: 2022
aging: {aging}
abv: 14.0
volume_ml: 750
price_eur: 12.50
serving_temp: "15–17 °C"
style_tags: [fruta roja]
pairing_tags: [carnes]
bottle:
  glass: "#2e3a2c"
  capsule: "#6d1f2f"
updated: 2026-11-30
---

## Nota de cata
Texto.
"""


def make_kb(tmp_path: Path, wines: dict[str, dict]) -> Path:
    for folder in ("wines", "guides", "store"):
        (tmp_path / folder).mkdir()
    for filename, fields in wines.items():
        values = {"id": filename, "do": "Rioja", "aging": "crianza", **fields}
        (tmp_path / "wines" / f"{filename}.md").write_text(WINE.format(**values), encoding="utf-8")
    return tmp_path


def run(validate_kb, kb: Path, *args: str) -> int:
    return validate_kb.main(["--kb-dir", str(kb), *args])


def test_valid_kb_writes_metadata(validate_kb, tmp_path, capsys):
    kb = make_kb(tmp_path, {"vino-a": {}})
    assert run(validate_kb, kb, "--write-metadata") == 0
    sidecar = json.loads((kb / "wines" / "vino-a.md.metadata.json").read_text(encoding="utf-8"))
    assert sidecar == {
        "metadataAttributes": {"doc_id": "vino-a", "doc_type": "wine", "title": "Vino de prueba"}
    }
    # Sin --write-metadata, unos sidecars al día pasan la validación.
    assert run(validate_kb, kb) == 0


def test_missing_sidecar_fails_without_write(validate_kb, tmp_path, capsys):
    kb = make_kb(tmp_path, {"vino-a": {}})
    assert run(validate_kb, kb) == 1
    assert "sidecar" in capsys.readouterr().err


def test_duplicate_id(validate_kb, tmp_path, capsys):
    kb = make_kb(tmp_path, {"vino-a": {}, "vino-b": {"id": "vino-a"}})
    assert run(validate_kb, kb) == 1
    err = capsys.readouterr().err
    assert "duplicado" in err


def test_unknown_do(validate_kb, tmp_path, capsys):
    kb = make_kb(tmp_path, {"vino-a": {"do": "Narnia"}})
    assert run(validate_kb, kb) == 1
    assert "do 'Narnia'" in capsys.readouterr().err


def test_invalid_aging(validate_kb, tmp_path, capsys):
    kb = make_kb(tmp_path, {"vino-a": {"aging": "centenario"}})
    assert run(validate_kb, kb) == 1
    assert "aging 'centenario'" in capsys.readouterr().err


def test_real_knowledge_base_is_valid(validate_kb):
    assert validate_kb.main([]) == 0
