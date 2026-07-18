"""
Testes consolidados dos 6 schemas downstream — Passo 2.5 do Block 2 (v3.1.0).

Cobre TestReport, SecurityReport, StaffReview, SentinelReport, Retrospective, ReviewReport.
Cada schema: 1 teste de criação válida + 1-3 testes de validators críticos + 1 test extra-field.
"""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from schemas.retrospective_schema import RetrospectiveSchema
from schemas.review_report_schema import ReviewReportSchema
from schemas.security_report_schema import (
    SecurityReportSchema,
    VulnerabilityEntry,
)
from schemas.sentinel_report_schema import GapEntry, SentinelReportSchema
from schemas.staff_review_schema import (
    RecommendationEntry,
    StaffReviewSchema,
)
from schemas.test_report_schema import CAValidationEntry, TestReportSchema


# ============ Aceitação mínima (smoke único — REL-03.1/TS-01) ============
# v5.6.0: os 6 testes `*_minimal_valid` com asserts-eco foram colapsados neste
# smoke de CONSTRUÇÃO (a construção falhar É o teste; preserva o caminho de
# aceitação de cada schema sem testar que "Pydantic devolve o que recebeu").

_MINIMAL_VALID: list[tuple[type, dict]] = [
    (TestReportSchema, dict(
        slug="proj-x", cobertura=85.5, testes_passing=42, fixtures_count=3,
        created_at="2026-04-26T00:00:00")),
    (SecurityReportSchema, dict(
        slug="proj-x", pip_audit_status="clean", score_geral=9.5,
        created_at="2026-04-26T00:00:00")),
    (StaffReviewSchema, dict(
        slug="proj-x", score_global=8.5, aprovado=True,
        created_at="2026-04-26T00:00:00")),
    (SentinelReportSchema, dict(
        slug="proj-x", score_2_7=4.5,
        subscores_2_7={"output_validation": 3.6, "memory_arch": 2.0},
        created_at="2026-04-26T00:00:00")),
    (RetrospectiveSchema, dict(
        slug="proj-x", score_global=8.0,
        score_pipeline={"00-brief": 9.0, "01-brainstorm": 8.5},
        created_at="2026-04-26T00:00:00")),
    (ReviewReportSchema, dict(
        slug="proj-x", score_global=8.0,
        dimensoes={"A": 8.0, "B": 7.5, "C": 9.0, "D": 8.5, "E": 9.0, "F": 7.0},
        aprovado=True, created_at="2026-04-26T00:00:00")),
]


def test_downstream_minimal_construction_smoke():
    for schema_cls, kwargs in _MINIMAL_VALID:
        try:
            schema_cls(**kwargs)
        except ValidationError as exc:  # pragma: no cover — diagnóstico
            pytest.fail(f"{schema_cls.__name__} rejeitou payload mínimo válido: {exc}")


# ============ TestReportSchema ============

def test_test_report_cobertura_range():
    with pytest.raises(ValidationError):
        TestReportSchema(
            slug="proj-x", cobertura=120.0,
            testes_passing=10, fixtures_count=1,
            created_at="2026-04-26T00:00:00",
        )


def test_ca_validation_entry_id_format():
    valid = CAValidationEntry(ca_id="CA-01", status="pass")
    assert valid.ca_id == "CA-01"
    valid_long = CAValidationEntry(ca_id="CA-100", status="pass")
    assert valid_long.ca_id == "CA-100"
    with pytest.raises(ValidationError):
        CAValidationEntry(ca_id="CA-1", status="pass")


def test_test_report_extra_field_rejected():
    with pytest.raises(ValidationError):
        TestReportSchema.model_validate(
            {"slug": "proj-x", "cobertura": 80.0, "testes_passing": 10,
             "fixtures_count": 1, "created_at": "2026-04-26T00:00:00",
             "rogue": "x"}
        )


# ============ SecurityReportSchema ============

def test_security_report_score_range():
    with pytest.raises(ValidationError):
        SecurityReportSchema(
            slug="proj-x", pip_audit_status="clean",
            score_geral=11.0,
            created_at="2026-04-26T00:00:00",
        )


def test_vulnerability_entry_severity_enum():
    v = VulnerabilityEntry(
        id="CVE-2024-1234", severity="high",
        package="lib-x", version_affected="1.0.0",
        description="exemplo de descrição",
    )
    assert v.severity == "high"
    with pytest.raises(ValidationError):
        VulnerabilityEntry(
            id="CVE-X", severity="urgente",
            package="lib", version_affected="1.0",
            description="exemplo",
        )


def test_security_report_audit_status_enum_rejected():
    with pytest.raises(ValidationError):
        SecurityReportSchema(
            slug="proj-x", pip_audit_status="passing",
            score_geral=8.0, created_at="2026-04-26T00:00:00",
        )


# ============ StaffReviewSchema ============

def test_recommendation_priorities_enum():
    valid = RecommendationEntry(
        titulo="rec exemplo", descricao="descricao suficiente",
        prioridade="P0", esforco="M", blast_radius="modulo",
    )
    assert valid.prioridade == "P0"
    with pytest.raises(ValidationError):
        RecommendationEntry(
            titulo="rec", descricao="descricao",
            prioridade="urgente", esforco="M", blast_radius="modulo",
        )


def test_staff_review_extra_field_rejected():
    with pytest.raises(ValidationError):
        StaffReviewSchema.model_validate(
            {"slug": "proj-x", "score_global": 8.0, "aprovado": True,
             "created_at": "2026-04-26T00:00:00", "rogue": "x"}
        )


# ============ SentinelReportSchema ============

def test_gap_entry_id_format():
    valid_new = GapEntry(
        id="GAP-NEW-002", titulo="exemplo gap",
        descricao="descricao com tamanho mínimo",
        impact="alto", esforco="M", indice=8.0,
    )
    assert valid_new.id == "GAP-NEW-002"
    valid_legacy = GapEntry(
        id="GAP-005", titulo="exemplo gap",
        descricao="descricao com tamanho mínimo",
        impact="medio", esforco="S", indice=5.0,
    )
    assert valid_legacy.id == "GAP-005"
    with pytest.raises(ValidationError):
        GapEntry(
            id="GAP-X", titulo="exemplo",
            descricao="descricao com tamanho mínimo",
            impact="alto", esforco="M", indice=5.0,
        )


def test_sentinel_subscore_range():
    with pytest.raises(ValidationError):
        SentinelReportSchema(
            slug="proj-x", score_2_7=4.5,
            subscores_2_7={"x": 11.0},
            created_at="2026-04-26T00:00:00",
        )


# ============ RetrospectiveSchema ============

def test_retrospective_score_pipeline_range():
    with pytest.raises(ValidationError):
        RetrospectiveSchema(
            slug="proj-x", score_global=8.0,
            score_pipeline={"x": 11.0},
            created_at="2026-04-26T00:00:00",
        )


def test_retrospective_extra_field_rejected():
    with pytest.raises(ValidationError):
        RetrospectiveSchema.model_validate(
            {"slug": "proj-x", "score_global": 8.0,
             "created_at": "2026-04-26T00:00:00", "rogue": "x"}
        )


# ============ ReviewReportSchema ============

def test_review_report_dimension_score_range():
    with pytest.raises(ValidationError):
        ReviewReportSchema(
            slug="proj-x", score_global=8.0,
            dimensoes={"A": 11.0},
            created_at="2026-04-26T00:00:00",
        )


def test_review_report_dimension_letter_enum():
    with pytest.raises(ValidationError):
        ReviewReportSchema(
            slug="proj-x", score_global=8.0,
            dimensoes={"Z": 5.0},
            created_at="2026-04-26T00:00:00",
        )
