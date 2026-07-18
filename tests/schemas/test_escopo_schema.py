"""
Testes do `EscopoSchema` — Passo 2.3 do Block 2 (v3.1.0).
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
from schemas.escopo_schema import EscopoSchema, FuncionalidadeEntry

FIXTURES = Path(__file__).parent / "fixtures"


def test_load_valid_escopo():
    esc = validate_md_against_schema(FIXTURES / "escopo-sample.md", EscopoSchema)
    assert esc.slug == "sample-escopo"
    assert esc.tamanho_classificado == "MEDIUM"
    assert len(esc.funcionalidades_completas) == 5
    assert esc.funcionalidades_completas[0].prioridade == "P0"


def test_funcionalidade_prioridade_enum_rejected():
    with pytest.raises(ValidationError):
        FuncionalidadeEntry(
            nome="X feature", prioridade="P3",
            descricao="exemplo de descricao mínima",
        )


def test_funcionalidade_prioridade_p0_p1_p2_accepted():
    for p in ("P0", "P1", "P2"):
        f = FuncionalidadeEntry(
            nome="X feature", prioridade=p,
            descricao="exemplo de descricao mínima",
        )
        assert f.prioridade == p


def test_escopo_slug_invalid_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "escopo-sample.md")
    fm["slug"] = "Invalid Slug"
    target = tmp_path / "escopo-invalid.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError, match="slug"):
        validate_md_against_schema(target, EscopoSchema)


def test_escopo_tamanho_invalid_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "escopo-sample.md")
    fm["tamanho_classificado"] = "GIGANTE"
    target = tmp_path / "escopo-invalid.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, EscopoSchema)


def test_escopo_extra_field_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "escopo-sample.md")
    fm["rogue"] = "x"
    target = tmp_path / "escopo-rogue.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError) as exc:
        validate_md_against_schema(target, EscopoSchema)
    assert "rogue" in str(exc.value)


def test_escopo_mvp_slug_validated(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "escopo-sample.md")
    fm["mvp"] = ["Feature With Spaces"]
    target = tmp_path / "escopo-bad-mvp.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError, match="slug"):
        validate_md_against_schema(target, EscopoSchema)


# v5.6.0 (REL-03.1): `test_escopo_funcionalidades_default_empty` podado
# (eco de defaults do framework — TS-01).
