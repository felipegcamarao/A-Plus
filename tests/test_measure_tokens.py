"""REL-04 C2 — testes do instrumento de medição de tokens (tools/measure_tokens.py).

O driver é o instrumento da condição de release REL-04.8 (antes/depois com a
mesma régua). Propriedades verificadas:
- determinismo: mesmo manifest + mesma árvore ⇒ mesmos totais e mesmo markdown;
- aritmética: total = Σ len(utf-8)//4 dos arquivos listados;
- honestidade: arquivo inexistente no manifest ⇒ FileNotFoundError (nunca 0
  silencioso) e exit 2 no CLI;
- o manifest v5 versionado é válido contra a árvore real (baseline reproduzível).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
_DRIVER = _ROOT / "tools" / "measure_tokens.py"
_V5_MANIFEST = _ROOT / "tools" / "token-manifests" / "v5.json"


def _load_driver():
    spec = importlib.util.spec_from_file_location("measure_tokens", _DRIVER)
    mod = importlib.util.module_from_spec(spec)
    sys.modules.setdefault("measure_tokens", mod)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def driver():
    return _load_driver()


def _make_manifest(tmp_path: Path, files: dict[str, str]) -> Path:
    """Cria árvore fake + manifest apontando para ela (paths relativos)."""
    fases: dict[str, list[str]] = {}
    for rel, content in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        fases.setdefault("fase-x", []).append(rel)
    manifest = {
        "version": "teste",
        "cenarios": {"unico": {"descricao": "fixture", "fases": fases}},
    }
    mpath = tmp_path / "manifest.json"
    mpath.write_text(json.dumps(manifest), encoding="utf-8")
    return mpath


def test_total_is_sum_of_len_div_4(driver, tmp_path):
    files = {"a/um.md": "x" * 400, "a/dois.md": "y" * 1003}
    mpath = _make_manifest(tmp_path, files)
    result = driver.measure_manifest(mpath, root=tmp_path)
    cen = result["cenarios"]["unico"]
    assert cen["fases"]["fase-x"]["arquivos"]["a/um.md"] == 100
    assert cen["fases"]["fase-x"]["arquivos"]["a/dois.md"] == 250  # 1003//4
    assert cen["total"] == 350


def test_deterministic_markdown(driver, tmp_path):
    mpath = _make_manifest(tmp_path, {"f.md": "conteúdo estável" * 10})
    r1 = driver.measure_manifest(mpath, root=tmp_path)
    r2 = driver.measure_manifest(mpath, root=tmp_path)
    assert r1 == r2
    md1 = driver.render_markdown(r1, mpath.name)
    md2 = driver.render_markdown(r2, mpath.name)
    assert md1 == md2
    assert "Orçamento de tokens" in md1


def test_missing_file_raises_never_counts_zero(driver, tmp_path):
    mpath = _make_manifest(tmp_path, {"existe.md": "abc"})
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    manifest["cenarios"]["unico"]["fases"]["fase-x"].append("nao-existe.md")
    mpath.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(FileNotFoundError, match="nao-existe.md"):
        driver.measure_manifest(mpath, root=tmp_path)


def test_cli_exit_2_on_missing_file(driver, tmp_path, capsys):
    mpath = _make_manifest(tmp_path, {"existe.md": "abc"})
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    manifest["cenarios"]["unico"]["fases"]["fase-x"] = ["fantasma.md"]
    mpath.write_text(json.dumps(manifest), encoding="utf-8")
    # CLI resolve contra a raiz REAL do workspace — "fantasma.md" não existe lá.
    assert driver.main(["--manifest", str(mpath)]) == 2
    assert "ERRO" in capsys.readouterr().err


def test_v5_manifest_is_valid_against_real_tree(driver):
    """O manifest v5 versionado mede a árvore real sem erro e os totais são
    positivos e ordenados: completo ≥ típico ≥ mínimo (baseline REL-04.8)."""
    result = driver.measure_manifest(_V5_MANIFEST)
    totals = {n: c["total"] for n, c in result["cenarios"].items()}
    assert set(totals) == {
        "tipico-greenfield", "minimo-sem-opcionais", "completo-decomposto",
    }
    assert totals["completo-decomposto"] >= totals["tipico-greenfield"]
    assert totals["tipico-greenfield"] >= totals["minimo-sem-opcionais"]
    assert totals["minimo-sem-opcionais"] > 0
