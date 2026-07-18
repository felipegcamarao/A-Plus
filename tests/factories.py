"""Factories canônicas da suíte (v5.6.0 / REL-03.1 — fecha TS-05).

SSOT dos builders `minimal_*`/`make_*` que antes viviam copiados em cada
arquivo (padrão `minimal_handoff` tinha 66 ocorrências em 2 arquivos e 3
builders `_make_handoff` idênticos em tests/helpers). Convenção:

    obj = make_handoff()                       # mínimo válido
    obj = make_handoff(next_agent="03-plan")   # override pontual

Todos os builders produzem instâncias VÁLIDAS contra o schema de engine/
— quem quiser exercitar rejeição passa o override inválido explicitamente
(ou usa os kwargs `*_kwargs()` e muta o dict antes de validar).
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from schemas.context_schema import RSEntry, StackEntry
from schemas.handoff_schema import DecisionEntry, HandoffSchema


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# ─────────────────────────────────────────────────────────────────────────────
# HandoffSchema
# ─────────────────────────────────────────────────────────────────────────────


def minimal_handoff_kwargs(**overrides) -> dict:
    """Kwargs mínimos válidos de HandoffSchema (transição 01→02 por default)."""
    base: dict = dict(
        run_id=uuid4(),
        handoff_id=uuid4(),
        created_at=utc_now(),
        previous_agent="01-Brainstorm",
        next_agent="02-Threat",
        artifact_paths=[Path("/tmp/escopo.md")],
        context_summary="Resumo curto do handoff.",
    )
    base.update(overrides)
    return base


def make_handoff(**overrides) -> HandoffSchema:
    """HandoffSchema mínimo válido; overrides substituem defaults."""
    return HandoffSchema(**minimal_handoff_kwargs(**overrides))


def make_handoff_with_artifact(tmp_path: Path, **overrides) -> HandoffSchema:
    """HandoffSchema cujo artifact existe de verdade em tmp_path (p/ emit())."""
    artifact = tmp_path / "escopo.md"
    artifact.write_text("# escopo dummy\n", encoding="utf-8")
    base = dict(
        artifact_paths=[artifact],
        expected_artifacts=[(artifact, "EscopoSchema")],
        decision_log=[make_decision_entry()],
        invocation_mode="copilable",
    )
    base.update(overrides)
    return make_handoff(**base)


def make_decision_entry(**overrides) -> DecisionEntry:
    base: dict = dict(
        timestamp=utc_now(),
        agent_name="01-Brainstorm",
        decision="adotar template H para gate de satisfação extrema",
        reasoning="cobertura 23/23 + R-INV preserva humano-no-loop",
    )
    base.update(overrides)
    return DecisionEntry(**base)


# ─────────────────────────────────────────────────────────────────────────────
# ContextSchema (componentes)
# ─────────────────────────────────────────────────────────────────────────────


def make_rs_entry(**overrides) -> RSEntry:
    base: dict = dict(
        id="RS-007",
        descricao="requisito de exemplo",
        severity="critico",
        criterio_aceitacao="critério mínimo verificável",
        pertinencia="transversal",
    )
    base.update(overrides)
    return RSEntry(**base)


def make_stack_entry(**overrides) -> StackEntry:
    base: dict = dict(
        camada="linguagem",
        tecnologia="Python",
        versao="3.12",
        justificativa="padrão do workspace",
    )
    base.update(overrides)
    return StackEntry(**base)
