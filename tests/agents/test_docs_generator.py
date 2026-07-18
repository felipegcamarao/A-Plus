"""Testes do `_docs_generator.py` (Bloco 07 / Passo 7.3 — Pipeline A+ v4.4.0).

Cobertura canônica (≥5 testes):
  - generate_readme retorna string ≥80 linhas
  - generate_changelog tem 6 sub-headings Keep-a-Changelog
  - generate_mermaid_diagram contém '```mermaid' + tipo solicitado
  - build_docs_report retorna DocsReportSchema válido
  - generate_readme rejeita language='es' (R-07 — NÃO multi-idioma extra)
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

_AM_ROOT = Path(__file__).resolve().parents[2]
if str(_AM_ROOT) not in sys.path:
    sys.path.insert(0, str(_AM_ROOT))

from helpers._docs_generator import (  # noqa: E402
    build_docs_report,
    generate_changelog,
    generate_mermaid_diagram,
    generate_readme,
)
from schemas.docs_report_schema import DocsReportSchema  # noqa: E402


def test_generate_readme_returns_at_least_80_lines():
    """README template deve ter ≥80 linhas (smoke 7.7 GR-44-08)."""
    readme = generate_readme(
        project_slug="exemplo-fixture",
        version="1.0.0",
        description="Projeto fixture para testes.",
    )
    line_count = len(readme.split("\n"))
    assert line_count >= 80, f"README com apenas {line_count} linhas — esperado ≥80"
    # placeholders substituídos
    assert "{{project_slug}}" not in readme
    assert "{{version}}" not in readme
    assert "exemplo-fixture" in readme
    assert "1.0.0" in readme


def test_generate_changelog_has_six_keep_a_changelog_subheadings():
    """CHANGELOG deve seguir Keep-a-Changelog v1.1.0 com 6 seções canônicas."""
    changelog = generate_changelog("exemplo-fixture", "1.0.0")
    for section in (
        "### Added", "### Changed", "### Deprecated",
        "### Removed", "### Fixed", "### Security",
    ):
        assert section in changelog, f"CHANGELOG sem seção {section}"
    assert "## [Unreleased]" in changelog
    assert "## [1.0.0]" in changelog
    assert "Keep a Changelog" in changelog


def test_generate_mermaid_diagram_flowchart_contains_block_and_keyword():
    """Mermaid flowchart contém bloco ```mermaid + keyword 'flowchart'."""
    diagram = generate_mermaid_diagram("flowchart", "exemplo")
    assert "```mermaid" in diagram
    assert "flowchart" in diagram
    assert "exemplo" in diagram


def test_generate_mermaid_diagram_sequence_and_erd_canonical():
    """Mermaid sequence e ERD também são canônicos."""
    seq = generate_mermaid_diagram("sequence", "exemplo")
    assert "```mermaid" in seq
    assert "sequenceDiagram" in seq

    erd = generate_mermaid_diagram("erd", "exemplo")
    assert "```mermaid" in erd
    assert "erDiagram" in erd

    # tipo inválido levanta
    with pytest.raises(KeyError):
        generate_mermaid_diagram("classDiagram", "exemplo")  # type: ignore[arg-type]


def test_build_docs_report_returns_valid_schema(tmp_path):
    """build_docs_report compõe artefatos + retorna DocsReportSchema válido."""
    output_dir = tmp_path / "fixture-output"
    report = build_docs_report(
        project_slug="exemplo-fixture",
        version="1.0.0",
        description="Fixture canônica de teste.",
        output_dir=output_dir,
        diagram_type="flowchart",
    )
    assert isinstance(report, DocsReportSchema)
    assert report.project_slug == "exemplo-fixture"
    assert report.readme_path.exists()
    assert report.changelog_path.exists()
    assert report.release_notes_path.exists()
    assert len(report.mermaid_diagrams) == 1
    assert report.mermaid_diagrams[0].type == "flowchart"
    # model_validate idempotente
    DocsReportSchema.model_validate(report.model_dump())


def test_generate_readme_rejects_extra_languages():
    """R-07 (REGRA INVIOLÁVEL): apenas pt-BR. 'es', 'fr', 'de' → ValueError."""
    for bad_lang in ("es", "fr", "de", "en-US", "ja"):
        with pytest.raises(ValueError, match="R-07 violation"):
            generate_readme(
                project_slug="exemplo-fixture",
                version="1.0.0",
                description="x",
                language=bad_lang,
            )
    # pt-BR explícito também aceito
    out = generate_readme(
        project_slug="exemplo-fixture",
        version="1.0.0",
        description="x",
        language="pt-BR",
    )
    assert len(out.split("\n")) >= 80
