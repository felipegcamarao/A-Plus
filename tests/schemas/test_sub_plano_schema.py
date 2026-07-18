"""
Testes do `SubPlanoSchema` — Passo 2.4 do Block 2 (v3.1.0).
"""
from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from schemas._md_loader import (
    load_md_with_frontmatter,
    save_md_with_frontmatter,
    validate_md_against_schema,
)
from schemas.sub_plano_schema import PassoEntry, SubPlanoSchema

FIXTURES = Path(__file__).parent / "fixtures"


def _load_clean_fixture(tmp_path: Path) -> tuple[dict, str, Path]:
    """Carrega fixture e remove campo `ordere` (typo intencional para test extra-field)."""
    fm, body = load_md_with_frontmatter(FIXTURES / "sub-plano-sample.md")
    fm.pop("ordere", None)
    target = tmp_path / "sub-plano.md"
    save_md_with_frontmatter(target, fm, body)
    return fm, body, target


def test_load_valid_sub_plano(tmp_path: Path):
    _, _, target = _load_clean_fixture(tmp_path)
    sp = validate_md_against_schema(target, SubPlanoSchema)
    assert sp.ordem == 1
    assert len(sp.passos) == 3
    assert sp.passos[0].numero == "1.1"
    assert sp.passos[1].dependencias == ["1.1"]


def test_passo_numero_format_validated():
    valid = PassoEntry(
        numero="2.5", titulo="passo de exemplo",
        executado_por="implementation-executor (#04)",
        tempo_estimado="1h", objetivo="objetivo de teste",
        modo_execucao="direto",
        criterio_conclusao=["passou"],
    )
    assert valid.numero == "2.5"
    with pytest.raises(ValidationError, match="numero"):
        PassoEntry(
            numero="2", titulo="passo de exemplo",
            executado_por="implementation-executor (#04)",
            tempo_estimado="1h", objetivo="objetivo de teste",
            modo_execucao="direto",
            criterio_conclusao=["passou"],
        )


def test_passo_dependencias_validated():
    valid = PassoEntry(
        numero="2.1", titulo="passo de exemplo",
        executado_por="implementation-executor (#04)",
        tempo_estimado="1h", objetivo="objetivo de teste",
        modo_execucao="direto",
        dependencias=["1.5", "1.7"],
        criterio_conclusao=["passou"],
    )
    assert valid.dependencias == ["1.5", "1.7"]
    with pytest.raises(ValidationError, match="dependencia"):
        PassoEntry(
            numero="2.1", titulo="passo de exemplo",
            executado_por="implementation-executor (#04)",
            tempo_estimado="1h", objetivo="objetivo de teste",
            modo_execucao="direto",
            dependencias=["foo"],
            criterio_conclusao=["passou"],
        )


def test_passo_executor_enum_validated():
    with pytest.raises(ValidationError):
        PassoEntry(
            numero="2.1", titulo="passo de exemplo",
            executado_por="ChatGPT",
            tempo_estimado="1h", objetivo="objetivo",
            modo_execucao="direto",
            criterio_conclusao=["passou"],
        )


def test_sub_plano_extra_field_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "sub-plano-sample.md")
    target = tmp_path / "sub-plano-rogue.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError) as exc:
        validate_md_against_schema(target, SubPlanoSchema)
    assert "ordere" in str(exc.value)


def test_sub_plano_passos_min_length(tmp_path: Path):
    _, _, target = _load_clean_fixture(tmp_path)
    fm, body = load_md_with_frontmatter(target)
    fm["passos"] = []
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, SubPlanoSchema)


def test_sub_plano_objetivo_min_length(tmp_path: Path):
    _, _, target = _load_clean_fixture(tmp_path)
    fm, body = load_md_with_frontmatter(target)
    fm["objetivo_bloco"] = "curto"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, SubPlanoSchema)


def test_sub_plano_criterio_conclusao_required(tmp_path: Path):
    _, _, target = _load_clean_fixture(tmp_path)
    fm, body = load_md_with_frontmatter(target)
    fm["criterio_conclusao_bloco"] = []
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, SubPlanoSchema)
