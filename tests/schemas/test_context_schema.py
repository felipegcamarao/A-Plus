"""
Testes do `ContextSchema` — Passo 2.2 do Block 2 (v3.1.0).
"""
from __future__ import annotations

import warnings
from pathlib import Path

import pytest
from pydantic import ValidationError

from schemas._md_loader import load_md_with_frontmatter, save_md_with_frontmatter
from schemas.context_schema import (
    ContextSchema,
    PipelinePosition,
    RSEntry,
    StackEntry,
)

FIXTURES = Path(__file__).parent / "fixtures"


def _materialize_context(
    src_fixture: str, project_dir: Path, dst_filename: str
) -> Path:
    """Copia fixture substituindo `__FIXTURE_TMP__` por `project_dir` real (path absoluto)."""
    fm, body = load_md_with_frontmatter(FIXTURES / src_fixture)
    fm["caminho_projeto"] = str(project_dir)
    target = project_dir / dst_filename
    save_md_with_frontmatter(target, fm, body)
    return target


# --- Load canonical / alias / neither ---

def test_load_canonical_path_succeeds(tmp_path: Path):
    _materialize_context(
        "context-valid-sample.md", tmp_path, "context-sample-project.md"
    )
    ctx = ContextSchema.load(tmp_path, slug="sample-project")
    assert ctx.slug == "sample-project"
    assert ctx.nome_projeto == "Sample Project For Tests"
    assert ctx.tipo_projeto == "FerramentaInterna"
    assert len(ctx.requisitos_seguranca) == 1
    assert ctx.requisitos_seguranca[0].id == "RS-007"


# BREAKING v4.0.0 (ADR-008) — alias `context.md` REMOVIDO.
# Os testes anteriores `test_load_alias_emits_warning*` foram substituídos
# pelos testes de migração obrigatória abaixo.

def test_load_v4_breaking_slug_required(tmp_path: Path):
    """v4.0.0: slug=None levanta ValueError (era warning em v3.x)."""
    with pytest.raises(ValueError, match="slug.*obrigat"):
        ContextSchema.load(tmp_path, slug=None)


def test_load_v4_breaking_legacy_context_md_raises_with_migration_hint(tmp_path: Path):
    """v4.0.0: context.md legacy sozinho → erro com instrução de migração."""
    _materialize_context("context-alias-legacy.md", tmp_path, "context.md")
    with pytest.raises(FileNotFoundError, match="migrate_v3_to_v4"):
        ContextSchema.load(tmp_path, slug="legacy-alias")


def test_load_neither_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="Passaporte canônico não encontrado"):
        ContextSchema.load(tmp_path, slug="ghost")


# --- Slug / run_id / schema_version validation ---

def test_slug_invalid_uppercase_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(
        FIXTURES / "context-valid-sample.md"
    )
    fm["caminho_projeto"] = str(tmp_path)
    fm["slug"] = "Sample-Project"
    target = tmp_path / "context-Sample-Project.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError, match="slug"):
        from schemas._md_loader import validate_md_against_schema
        validate_md_against_schema(target, ContextSchema)


def test_run_id_invalid_uuid_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(
        FIXTURES / "context-valid-sample.md"
    )
    fm["caminho_projeto"] = str(tmp_path)
    fm["run_id"] = "not-a-valid-uuid"
    target = tmp_path / "context-sample-project.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        ContextSchema.load(tmp_path, slug="sample-project")


def test_schema_version_invalid_format_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(
        FIXTURES / "context-valid-sample.md"
    )
    fm["caminho_projeto"] = str(tmp_path)
    fm["schema_version"] = "3.0"
    target = tmp_path / "context-sample-project.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError, match="schema_version"):
        ContextSchema.load(tmp_path, slug="sample-project")


# --- RSEntry validation ---

def test_rs_entry_id_format_validated():
    valid_short = RSEntry(
        id="RS-007", descricao="exemplo", severity="critico",
        criterio_aceitacao="critério mínimo", pertinencia="transversal",
    )
    valid_canonical = RSEntry(
        id="RS-SEG-007", descricao="exemplo", severity="medio",
        criterio_aceitacao="critério mínimo", pertinencia="auth",
    )
    assert valid_short.id == "RS-007"
    assert valid_canonical.id == "RS-SEG-007"
    with pytest.raises(ValidationError, match="RS id inválido"):
        RSEntry(
            id="rs-007", descricao="exemplo", severity="baixo",
            criterio_aceitacao="critério mínimo", pertinencia="transversal",
        )
    with pytest.raises(ValidationError, match="RS id inválido"):
        RSEntry(
            id="RS-7", descricao="exemplo", severity="baixo",
            criterio_aceitacao="critério mínimo", pertinencia="transversal",
        )


def test_rs_entry_severity_enum_rejected():
    with pytest.raises(ValidationError):
        RSEntry(
            id="RS-001", descricao="exemplo", severity="alto",
            criterio_aceitacao="critério mínimo", pertinencia="transversal",
        )


# --- Strictness ---

def test_extra_field_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(
        FIXTURES / "context-valid-sample.md"
    )
    fm["caminho_projeto"] = str(tmp_path)
    fm["rogue_field"] = "boom"
    target = tmp_path / "context-sample-project.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError) as exc:
        ContextSchema.load(tmp_path, slug="sample-project")
    assert "rogue_field" in str(exc.value)


# --- Roundtrip / save → load ---

def test_save_then_load_roundtrip(tmp_path: Path):
    target = _materialize_context(
        "context-valid-sample.md", tmp_path, "context-sample-project.md"
    )
    ctx_a = ContextSchema.load(tmp_path, slug="sample-project")

    fm, body = load_md_with_frontmatter(target)
    save_md_with_frontmatter(target, fm, body)
    ctx_b = ContextSchema.load(tmp_path, slug="sample-project")

    assert ctx_a.run_id == ctx_b.run_id
    assert ctx_a.requisitos_seguranca == ctx_b.requisitos_seguranca


# --- Path validators ---

def test_caminho_projeto_relative_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(
        FIXTURES / "context-valid-sample.md"
    )
    fm["caminho_projeto"] = "relative/path"
    target = tmp_path / "context-sample-project.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError, match="absoluto"):
        ContextSchema.load(tmp_path, slug="sample-project")


def test_caminho_projeto_nonexistent_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(
        FIXTURES / "context-valid-sample.md"
    )
    fm["caminho_projeto"] = str(tmp_path / "no-such-folder")
    target = tmp_path / "context-sample-project.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError, match="não existe"):
        ContextSchema.load(tmp_path, slug="sample-project")


# --- Tipo / Pipeline / Artefatos ---

def test_tipo_projeto_enum_rejected_invalid(tmp_path: Path):
    fm, body = load_md_with_frontmatter(
        FIXTURES / "context-valid-sample.md"
    )
    fm["caminho_projeto"] = str(tmp_path)
    fm["tipo_projeto"] = "WebApp"
    target = tmp_path / "context-sample-project.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        ContextSchema.load(tmp_path, slug="sample-project")


def test_artefatos_path_resolved(tmp_path: Path):
    _materialize_context(
        "context-valid-sample.md", tmp_path, "context-sample-project.md"
    )
    ctx = ContextSchema.load(tmp_path, slug="sample-project")
    assert "escopo" in ctx.artefatos
    assert isinstance(ctx.artefatos["escopo"], Path)


def test_pipeline_position_out_of_range_rejected():
    # v6.2.0/MB-5 (Q3/REL-06): fase_atual apertada para le=7 (a v6 escreve
    # 0-7); 13 segue fora do range também para proxima_fase (janela 0-12).
    with pytest.raises(ValidationError):
        PipelinePosition(fase_atual=13, fase_concluidas=[], proxima_fase=13)


def test_pipeline_position_fase_atual_8_rejected():
    # v6.2.0/MB-5 (Q3/REL-06, CA-14): teste NEGATIVO do aperto — fase_atual=8
    # (primeiro valor fora do range v6) é rejeitada; nenhum artefato vivo
    # escreve >7 (grep-prova no implementation-log do ciclo engine-v620).
    with pytest.raises(ValidationError, match="fase_atual"):
        PipelinePosition(fase_atual=8, fase_concluidas=[], proxima_fase=8)


def test_pipeline_position_terminal_v6_e_janela_de_leitura_v5():
    # v6.2.0/MB-5 (Q3): fase terminal v6 (7) é in-range para fase_atual;
    # proxima_fase e fase_concluidas PRESERVAM a janela de leitura 0-12 da
    # topologia v5 (ADR-069) — histórico legítimo na numeração antiga.
    pos = PipelinePosition(
        fase_atual=7,
        fase_concluidas=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
        proxima_fase=12,
    )
    assert pos.fase_atual == 7
    assert pos.proxima_fase == 12
    assert pos.fase_concluidas[-1] == 11


def test_pipeline_position_fase_concluidas_13_rejected():
    # v5.0.0/MB-08: fase_concluidas com 13 (fora de 0-12) é rejeitada com 0-12.
    with pytest.raises(ValidationError, match="0-12"):
        PipelinePosition(fase_atual=7, fase_concluidas=[13], proxima_fase=12)


# --- Mapping RS→passo (GAP-NEW-016) ---

def test_mapping_rs_critical_filterable(tmp_path: Path):
    _materialize_context(
        "context-valid-sample.md", tmp_path, "context-sample-project.md"
    )
    ctx = ContextSchema.load(tmp_path, slug="sample-project")
    criticos = [rs.id for rs in ctx.requisitos_seguranca if rs.severity == "critico"]
    assert criticos == ["RS-007"]


# --- StackEntry ---

def test_stack_entry_strict():
    s = StackEntry(
        camada="linguagem", tecnologia="Python", versao="3.11",
        justificativa="padrão",
    )
    assert s.camada == "linguagem"
    with pytest.raises(ValidationError):
        StackEntry.model_validate(
            {"camada": "x", "tecnologia": "y", "versao": "1",
             "justificativa": "z", "rogue": "boom"}
        )
