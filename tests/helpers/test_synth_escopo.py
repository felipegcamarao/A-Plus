"""Testes do helper _synth_escopo (ADR-025) — modo Fast-Track.

Pipeline A+ v4.2.1 — gera escopo-[slug].md sintético a partir de
context-[slug].md quando o usuário escolhe Fast-Track no #00-Brief-Agent.

Cobertura:
  - Geração básica produz arquivo com markers synth no corpo.
  - Idempotência: 2ª chamada raise FileExistsError.
  - MVP é inferido das métricas de sucesso do passaporte (F01..FNN).
  - Frontmatter gerado passa EscopoSchema.model_validate() (R-08).
"""
from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
import yaml

from helpers._synth_escopo import synthesize_from_context
from schemas.escopo_schema import EscopoSchema


CONTEXT_FIXTURE = """---
nome_projeto: "Meu Projeto"
slug: "meu-projeto"
run_id: "{run_id}"
schema_version: "3.1.0"
caminho_projeto: "{path}"
tipo_projeto: "CLI"
modo_execucao_pipeline: "fast_track"
objetivo_1_linha: "Faz X com Y"
publico_alvo: "Devs"
metricas_sucesso:
  - "Métrica A"
  - "Métrica B"
fora_do_escopo_mvp:
  - "Não tem Z"
restricoes: []
stack_obrigatoria: []
integracoes_obrigatorias: []
requisitos_seguranca: []
artefatos: []
pipeline_position: 0
adrs: []
created_at: "2026-05-22T00:00:00+00:00"
updated_at: "2026-05-22T00:00:00+00:00"
---

# Contexto
Conteúdo do passaporte (corpo).
"""


def _write_context_fixture(tmp_path: Path) -> Path:
    """Escreve um context-meu-projeto.md fixture no tmp_path."""
    ctx = tmp_path / "context-meu-projeto.md"
    posix_path = str(tmp_path).replace("\\", "/")
    ctx.write_text(
        CONTEXT_FIXTURE.format(run_id=uuid4(), path=posix_path),
        encoding="utf-8",
    )
    return ctx


def test_synthesize_basic(tmp_path):
    """Geração básica: arquivo gerado tem markers synth no corpo + nome do projeto."""
    ctx = _write_context_fixture(tmp_path)

    out = synthesize_from_context(ctx, tmp_path)

    assert out.exists(), "escopo-[slug].md deve ser gerado"
    assert out.name == "escopo-meu-projeto.md"
    content = out.read_text(encoding="utf-8")
    assert "is_synthetic: true" in content, (
        "Body deve conter marker 'is_synthetic: true' (ADR-025)"
    )
    assert "Meu Projeto" in content
    assert "Fast-Track" in content, "Body deve indicar modo Fast-Track"


def test_synthesize_refuses_overwrite(tmp_path):
    """2ª chamada para o mesmo slug raise FileExistsError (idempotência)."""
    ctx = _write_context_fixture(tmp_path)

    synthesize_from_context(ctx, tmp_path)

    with pytest.raises(FileExistsError):
        synthesize_from_context(ctx, tmp_path)


def test_synthesize_mvp_inferred_from_metricas(tmp_path):
    """MVP é inferido das métricas de sucesso (F01, F02, ...)."""
    ctx = _write_context_fixture(tmp_path)

    out = synthesize_from_context(ctx, tmp_path)
    content = out.read_text(encoding="utf-8")

    assert "Métrica A" in content
    assert "Métrica B" in content
    assert "F01" in content
    assert "F02" in content


def test_synthesize_validates_against_escopo_schema(tmp_path):
    """Frontmatter gerado deve passar EscopoSchema.model_validate() (R-08)."""
    ctx = _write_context_fixture(tmp_path)

    out = synthesize_from_context(ctx, tmp_path)

    text = out.read_text(encoding="utf-8")
    frontmatter_yaml = text.split("---")[1]
    fm = yaml.safe_load(frontmatter_yaml)

    # Não deve raise — frontmatter é estritamente EscopoSchema-compatible
    validated = EscopoSchema.model_validate(fm)
    assert validated.slug == "meu-projeto"
    assert validated.nome_projeto == "Meu Projeto"
    # 2 métricas → MEDIUM/SMALL classification (2 features = SMALL)
    assert validated.tamanho_classificado in ("SMALL", "MEDIUM", "LARGE")
    # decisoes_aprovadas tem o marker synth canônico
    assert any(
        "synthetic-mode-fast-track-adr-025" in d
        for d in validated.decisoes_aprovadas
    ), "decisoes_aprovadas deve conter marker ADR-025"


def test_synthesize_raises_on_missing_slug(tmp_path):
    """context.md sem campo slug raise ValueError (defesa em profundidade)."""
    ctx = tmp_path / "context-broken.md"
    ctx.write_text(
        "---\nnome_projeto: \"X\"\n---\n# body",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="slug"):
        synthesize_from_context(ctx, tmp_path)


def test_synthesize_raises_on_no_frontmatter(tmp_path):
    """context.md sem frontmatter YAML raise ValueError."""
    ctx = tmp_path / "context-noframe.md"
    ctx.write_text("# só corpo, sem frontmatter\n", encoding="utf-8")

    with pytest.raises(ValueError, match="frontmatter"):
        synthesize_from_context(ctx, tmp_path)


def test_synthesize_large_project_classification(tmp_path):
    """Projeto com 5 métricas vira LARGE (≥5 features)."""
    large_ctx = """---
nome_projeto: "Big Project"
slug: "big-project"
run_id: "{run_id}"
schema_version: "3.1.0"
caminho_projeto: "{path}"
tipo_projeto: "SaaS"
objetivo_1_linha: "Faz tudo"
publico_alvo: "Todos"
metricas_sucesso:
  - "Métrica A"
  - "Métrica B"
  - "Métrica C"
  - "Métrica D"
  - "Métrica E"
fora_do_escopo_mvp: []
restricoes: []
stack_obrigatoria: []
integracoes_obrigatorias: []
requisitos_seguranca: []
artefatos: []
pipeline_position: 0
adrs: []
created_at: "2026-05-22T00:00:00+00:00"
---

# body
"""
    ctx = tmp_path / "context-big-project.md"
    posix_path = str(tmp_path).replace("\\", "/")
    ctx.write_text(
        large_ctx.format(run_id=uuid4(), path=posix_path),
        encoding="utf-8",
    )

    out = synthesize_from_context(ctx, tmp_path)
    fm = yaml.safe_load(out.read_text(encoding="utf-8").split("---")[1])
    assert fm["tamanho_classificado"] == "LARGE"
    # 5 features capeadas: F01..F05; P0 nos 3 primeiros, P1 nos 2 restantes
    assert len(fm["funcionalidades_completas"]) == 5
    assert fm["funcionalidades_completas"][0]["prioridade"] == "P0"
    assert fm["funcionalidades_completas"][4]["prioridade"] == "P1"
