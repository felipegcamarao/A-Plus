"""
Testes do `PlanoIndexSchema` — Passo 2.4 do Block 2 (v3.1.0).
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
from schemas.plano_index_schema import (
    ADREntry,
    MilestoneBlockRef,
    PlanoIndexSchema,
)

FIXTURES = Path(__file__).parent / "fixtures"


def test_load_valid_plano_index():
    pi = validate_md_against_schema(FIXTURES / "plano-index-sample.md", PlanoIndexSchema)
    assert pi.slug == "sample-plan"
    assert pi.tamanho_projeto == "MEDIUM"
    assert len(pi.ordem_execucao) == 2
    assert len(pi.adrs) == 1
    assert pi.adrs[0].id == "ADR-001"


def test_adr_id_format_validated():
    valid = ADREntry(
        id="ADR-001", titulo="Sample ADR",
        data="2026-04-01", status="Aceito",
        contexto="Contexto suficiente.",
        decisao="Decisão suficiente.",
        criterio_revisao="Critério de revisão suficiente.",
    )
    assert valid.id == "ADR-001"
    with pytest.raises(ValidationError, match="ADR id inválido"):
        ADREntry(
            id="ADR-1", titulo="Sample",
            data="2026-04-01", status="Aceito",
            contexto="Contexto suficiente.",
            decisao="Decisão suficiente.",
            criterio_revisao="Critério de revisão suficiente.",
        )


def test_adr_status_enum_validated():
    for s in ("Aceito", "Rejeitado", "Substituído", "Proposto"):
        ADREntry(
            id="ADR-001", titulo="Sample",
            data="2026-04-01", status=s,
            contexto="Contexto suficiente.",
            decisao="Decisão suficiente.",
            criterio_revisao="Critério de revisão suficiente.",
        )
    with pytest.raises(ValidationError):
        ADREntry(
            id="ADR-001", titulo="Sample",
            data="2026-04-01", status="Pendente",
            contexto="Contexto suficiente.",
            decisao="Decisão suficiente.",
            criterio_revisao="Critério de revisão suficiente.",
        )


def test_milestone_block_ordem_range():
    valid = MilestoneBlockRef(
        ordem=1, sub_plano_path="01.md",
        bloco_tematico="x" * 5, versao_alvo="v1.0.0",
        passos_count=3, pre_requisitos=[], estimativa="1 semana",
    )
    assert valid.ordem == 1
    with pytest.raises(ValidationError):
        MilestoneBlockRef(
            ordem=17, sub_plano_path="x.md",  # ADR-023: cap ampliado para 16; rejeição passa a ser >16
            bloco_tematico="bloco", versao_alvo="v1.0.0",
            passos_count=1, pre_requisitos=[], estimativa="1d",
        )


def test_plano_index_ordem_execucao_unique_and_sequential(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "plano-index-sample.md")
    fm["ordem_execucao"][1]["ordem"] = 1
    target = tmp_path / "plano-bad.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError, match="duplicadas|sequencial"):
        validate_md_against_schema(target, PlanoIndexSchema)


def test_plano_index_extra_field_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "plano-index-sample.md")
    fm["rogue"] = "boom"
    target = tmp_path / "plano-rogue.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, PlanoIndexSchema)


def test_plano_index_resumo_min_length(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "plano-index-sample.md")
    fm["resumo_executivo"] = "muito curto"
    target = tmp_path / "plano-short.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, PlanoIndexSchema)


def test_plano_index_slug_invalid_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "plano-index-sample.md")
    fm["slug"] = "Sample Plan"
    target = tmp_path / "plano-bad-slug.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError, match="slug"):
        validate_md_against_schema(target, PlanoIndexSchema)
