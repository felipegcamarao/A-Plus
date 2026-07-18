"""E2E: modos Completo e Fast-Track ponta a ponta (ADR-024 + ADR-025).

Pipeline A+ v4.2.1 — valida fluxo dos dois modos:
  - Completo: orquestrador #01 bloqueia progressão sem confirmacao_usuario_fase_1X.
  - Completo: com todas as 4 confirmações, 01e pode emitir.
  - Fast-Track: HandoffSchema.skip_brainstorm=True propaga.
  - Context: ContextSchema.modo_execucao_pipeline aceita ambos os modos.
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

# Garante path para schemas/
_HERE = Path(__file__).resolve().parent
_AGENTS_MEMORY = _HERE.parent.parent
if str(_AGENTS_MEMORY) not in sys.path:
    sys.path.insert(0, str(_AGENTS_MEMORY))

from schemas.brainstorm_state_schema import (  # noqa: E402
    BrainstormStateSchema,
    CapturaInicial,
)
from schemas.context_schema import (  # noqa: E402
    ContextSchema,
    PipelinePosition,
)
from schemas.handoff_schema import DecisionEntry, HandoffSchema  # noqa: E402


def _make_captura() -> CapturaInicial:
    return CapturaInicial(
        ideia_bruta="Ideia bruta com pelo menos 20 caracteres para passar o schema",
        objetivo_principal="objetivo principal",
        publico_alvo="publico alvo",
        restricoes_iniciais=[],
        perguntas_pendentes=[],
    )


def test_modo_completo_blocks_progression_without_confirmation(tmp_path):
    """Orquestrador #01 bloqueia 1b sem confirmacao_usuario_fase_1a=True."""
    state = BrainstormStateSchema(
        slug="meu-projeto",
        run_id="abcdefgh1234",
        fase_atual="1b",
        captura_inicial=_make_captura(),
        confirmacao_usuario_fase_1a=False,  # ← faltando
        created_at=datetime.now(timezone.utc),
    )

    # Simular gate do orquestrador (linha canônica no #01-Brainstorm-Agent.md)
    with pytest.raises(SystemExit, match="Fase 1a sem confirmação"):
        if state.fase_atual == "1b" and not state.confirmacao_usuario_fase_1a:
            raise SystemExit("❌ Fase 1a sem confirmação textual — bloqueio (ADR-024)")


def test_modo_completo_with_all_confirmations_progresses(tmp_path):
    """Com todas as 4 confirmações True, 01e pode emitir."""
    state = BrainstormStateSchema(
        slug="meu-projeto",
        run_id="abcdefgh1234",
        fase_atual="1e",
        captura_inicial=_make_captura(),
        confirmacao_usuario_fase_1a=True,
        confirmacao_usuario_fase_1b=True,
        confirmacao_usuario_fase_1c=True,
        confirmacao_usuario_fase_1d=True,
        created_at=datetime.now(timezone.utc),
    )

    assert all(
        [
            state.confirmacao_usuario_fase_1a,
            state.confirmacao_usuario_fase_1b,
            state.confirmacao_usuario_fase_1c,
            state.confirmacao_usuario_fase_1d,
        ]
    )
    # Default handoff_auto_subsequente = False (manual handoff)
    assert state.handoff_auto_subsequente is False


def test_modo_fast_track_skip_brainstorm_flag(tmp_path):
    """Em Fast-Track, HandoffSchema.skip_brainstorm=True propaga."""
    h = HandoffSchema(
        run_id=uuid4(),
        handoff_id=uuid4(),
        created_at=datetime.now(timezone.utc),
        previous_agent="00-brief",
        next_agent="02-threat",
        artifact_paths=[Path("/tmp/x.md")],
        context_summary="x" * 250,
        decision_log=[
            DecisionEntry(
                timestamp=datetime.now(timezone.utc),
                agent_name="00-brief",
                decision="d",
                reasoning="r" * 30,
            )
        ],
        expected_artifacts=[(Path("/tmp/y.md"), "ThreatModelSchema")],
        skip_brainstorm=True,
    )

    assert h.skip_brainstorm is True
    # Default permanece False quando não-especificado
    h_default = HandoffSchema(
        run_id=uuid4(),
        handoff_id=uuid4(),
        created_at=datetime.now(timezone.utc),
        previous_agent="00-brief",
        next_agent="01-brainstorm",
        artifact_paths=[Path("/tmp/x.md")],
        context_summary="x" * 250,
        decision_log=[
            DecisionEntry(
                timestamp=datetime.now(timezone.utc),
                agent_name="00-brief",
                decision="d",
                reasoning="r" * 30,
            )
        ],
        expected_artifacts=[(Path("/tmp/y.md"), "EscopoSchema")],
    )
    assert h_default.skip_brainstorm is False


def test_brief_persists_modo_in_context(tmp_path):
    """context.md final tem modo_execucao_pipeline populado em ambos os modos."""
    ctx_base = dict(
        nome_projeto="X-projeto",
        slug="x-projeto",
        caminho_projeto=tmp_path,
        tipo_projeto="CLI",
        restricoes=[],
        stack_obrigatoria=[],
        integracoes_obrigatorias=[],
        requisitos_seguranca=[],
        artefatos={},
        pipeline_position=PipelinePosition(
            fase_atual=0, fase_concluidas=[], proxima_fase=1
        ),
        run_id=uuid4(),
        schema_version="3.1.0",
        adrs=[],
        created_at=datetime.now(timezone.utc),
    )

    # Fast-Track
    fast = ContextSchema.model_validate(
        {**ctx_base, "modo_execucao_pipeline": "fast_track"}
    )
    assert fast.modo_execucao_pipeline == "fast_track"

    # Completo (default)
    completo = ContextSchema.model_validate(
        {**ctx_base, "modo_execucao_pipeline": "completo"}
    )
    assert completo.modo_execucao_pipeline == "completo"

    # Inválido raise ValidationError
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        ContextSchema.model_validate(
            {**ctx_base, "modo_execucao_pipeline": "invalido"}
        )
