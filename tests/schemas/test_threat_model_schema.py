"""
Testes do `ThreatModelSchema` — Passo 2.3 do Block 2 (v3.1.0).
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
from schemas.threat_model_schema import (
    RSDetailEntry,
    ThreatEntry,
    ThreatModelSchema,
)

FIXTURES = Path(__file__).parent / "fixtures"


def test_load_valid_threat_model():
    tm = validate_md_against_schema(
        FIXTURES / "threat-model-sample.md", ThreatModelSchema
    )
    assert tm.slug == "sample-threat-model"
    assert len(tm.threats) == 10
    assert tm.aprovado is True
    assert any(t.stride == "T" for t in tm.threats)
    rs_with_links = [r for r in tm.requisitos_seguranca if r.vinculado_a]
    assert len(rs_with_links) == 9


def test_threat_id_format_validated():
    valid = ThreatEntry(
        id="AT-01", nome="Bruteforce", stride="S",
        descricao="exemplo válido com tamanho mínimo",
        dread_3=5, dread_5=20,
    )
    assert valid.id == "AT-01"
    with pytest.raises(ValidationError, match="AT id inválido"):
        ThreatEntry(
            id="AT-1", nome="Threat exemplo", stride="S",
            descricao="exemplo de descrição válida",
            dread_3=5, dread_5=20,
        )
    with pytest.raises(ValidationError, match="AT id inválido"):
        ThreatEntry(
            id="at-01", nome="Threat exemplo", stride="S",
            descricao="exemplo de descrição válida",
            dread_3=5, dread_5=20,
        )


def test_stride_category_enum_validated():
    for s in ("S", "T", "R", "I", "D", "E"):
        ThreatEntry(
            id="AT-01", nome="Threat exemplo", stride=s,
            descricao="exemplo de descrição válida",
            dread_3=5, dread_5=20,
        )
    with pytest.raises(ValidationError):
        ThreatEntry(
            id="AT-01", nome="Threat exemplo", stride="X",
            descricao="exemplo de descrição válida",
            dread_3=5, dread_5=20,
        )


def test_dread_score_range_enforced():
    with pytest.raises(ValidationError):
        ThreatEntry(
            id="AT-01", nome="Threat exemplo", stride="S",
            descricao="exemplo de descrição válida",
            dread_3=11, dread_5=20,
        )
    with pytest.raises(ValidationError):
        ThreatEntry(
            id="AT-01", nome="Threat exemplo", stride="S",
            descricao="exemplo de descrição válida",
            dread_3=5, dread_5=51,
        )


def test_rs_detail_entry_vinculado_a_validated():
    valid = RSDetailEntry(
        id="RS-001", descricao="exemplo válido",
        severity="critico", criterio_aceitacao="critério OK",
        pertinencia="auth", vinculado_a=["AT-01", "AT-02"],
    )
    assert valid.vinculado_a == ["AT-01", "AT-02"]
    with pytest.raises(ValidationError, match="vinculado_a"):
        RSDetailEntry(
            id="RS-001", descricao="exemplo válido",
            severity="critico", criterio_aceitacao="critério OK",
            pertinencia="auth", vinculado_a=["AT-1"],
        )


def test_threat_model_escopo_resumo_min_length(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "threat-model-sample.md")
    fm["escopo_resumo"] = "muito curto"
    target = tmp_path / "tm-short.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, ThreatModelSchema)


def test_threat_model_extra_field_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "threat-model-sample.md")
    fm["rogue"] = "x"
    target = tmp_path / "tm-rogue.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, ThreatModelSchema)


# v5.6.0 (REL-03.1): `aprovado_default_false` podado (eco de default — TS-01).
