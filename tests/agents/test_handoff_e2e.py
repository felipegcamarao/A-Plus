"""Suíte E2E auto_handoff.emit() — Block 07 v4.2.0 rollout (Pipeline A+ Pós-v4).

Topologia derivada da SSOT (`PHASE_LABELS` + `SEQUENCE_SPEC` — ADR-067 /
REL-04 C1): nenhuma lista literal de transições; a consolidação de fases não
deve exigir editar as parametrizações deste arquivo.

Cobre os cenários canônicos:
  - N transições parametrizadas (pares adjacentes da SSOT)
  - 12 gates parametrizados (G01..G12 ∈ CANONICAL_12_GATES) — falta dispara
    GateNotSatisfiedError
  - 1 cenário modo "auto" invoca próximo agente (mock invoke_subagent)
  - 1 cenário modo "copilable" produz prompt determinístico (sha256 estável)
  - 1 cenário #06-Security com block_next_phase=True (score < 6.0) — helper
    levanta BlockedNextPhaseError

API REAL (Block 06 — `helpers/auto_handoff.py`):

    emit(
        handoff: HandoffSchema,
        *,
        gates_passed: Iterable[str],
        gates_required: Iterable[str],
        harness_caps: HarnessCapabilities | None = None,
        mode_override: Literal["auto","copilable","hybrid"] | None = None,
        project_path: Path | None = None,
        carry_overs: Iterable[str] | None = None,
    ) -> EmitResult

Restrições aplicadas (R-04 / R-05): zero edits em código-fonte do helper;
todos os testes usam fixtures tmp_path + monkeypatch para isolamento total.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

# engine/ em sys.path antes dos imports de helpers/schemas (redundante com
# tests/conftest raiz; v5.0.0).
_AM_ROOT = Path(__file__).resolve().parents[2] / "engine"
if str(_AM_ROOT) not in sys.path:
    sys.path.insert(0, str(_AM_ROOT))

from helpers import auto_handoff  # noqa: E402
from helpers.auto_handoff import (  # noqa: E402
    CANONICAL_12_GATES,
    BlockedNextPhaseError,
    GateNotSatisfiedError,
    HarnessCapabilities,
    emit,
    emit_terminal,
)
from config import PHASE_LABELS  # noqa: E402  — SSOT de layout (ADR-075), consumo direto
from helpers._docs_generator import SEQUENCE_SPEC  # noqa: E402
from schemas.handoff_schema import (  # noqa: E402
    DecisionEntry,
    EmitResult,
    HandoffSchema,
)

# ── SSOT derivada (ADR-067 / REL-04 C1) ────────────────────────────────
_IDS: list[str] = sorted(PHASE_LABELS)  # "NN-nome" ordena por posição
_FIRST, _SECOND = _IDS[0], _IDS[1]
_ADJACENT: list[tuple[str, str]] = list(zip(_IDS, _IDS[1:]))


def _skip_pairs() -> list[tuple[str, str]]:
    """Pares da cadeia obrigatória que PULAM ≥1 fase opcional (SEQUENCE_SPEC)."""
    required = [i for i in _IDS if not SEQUENCE_SPEC[i]["opcional"]]
    adjacent = set(_ADJACENT)
    return [p for p in zip(required, required[1:]) if p not in adjacent]


def _make_handoff(
    *,
    previous: str,
    next_a: str,
    tmp_path: Path,
    block_next: bool = False,
    block_reason: str | None = None,
) -> HandoffSchema:
    """Fabrica HandoffSchema mínimo válido (todos os caps respeitados)."""
    artifact = tmp_path / f"{previous}-artifact.md"
    artifact.write_text("# stub artifact (smoke).", encoding="utf-8")
    return HandoffSchema(
        run_id=uuid4(),
        handoff_id=uuid4(),
        created_at=datetime.now(timezone.utc),
        previous_agent=previous,
        next_agent=next_a,
        artifact_paths=[artifact],
        context_summary=f"smoke {previous}->{next_a}",
        decision_log=[
            DecisionEntry(
                timestamp=datetime.now(timezone.utc),
                agent_name=previous,
                decision="smoke decision",
                reasoning="smoke reasoning",
            ),
        ],
        expected_artifacts=[(tmp_path / "next.md", "ContextSchema")],
        block_next_phase=block_next,
        block_reason=block_reason,
    )


# ═══════════════════════════════════════════════════════════════════════
# N cenários — transições canônicas (pares adjacentes derivados da SSOT)
# ═══════════════════════════════════════════════════════════════════════

CANONICAL_TRANSITIONS = _ADJACENT


@pytest.mark.parametrize("previous,next_a", CANONICAL_TRANSITIONS)
def test_transition_canonical_emits_copilable(
    previous: str, next_a: str, tmp_path: Path
) -> None:
    """Cada transição canônica produz EmitResult válido em modo copilable
    (default em harness sem spawn nativo).
    """
    handoff = _make_handoff(previous=previous, next_a=next_a, tmp_path=tmp_path)
    result = emit(
        handoff,
        gates_passed=set(),
        gates_required=set(),
        mode_override="copilable",
        project_path=tmp_path,
    )
    assert isinstance(result, EmitResult)
    assert result.mode == "copilable"
    assert result.invoked is False
    assert result.handoff_path is not None
    assert result.handoff_path.exists()
    assert result.prompt is not None
    assert previous in result.prompt
    assert next_a in result.prompt
    # Handoff JSON gravado contém previous/next corretos
    persisted = result.handoff_path.read_text(encoding="utf-8")
    assert f'"previous_agent": "{previous}"' in persisted
    assert f'"next_agent": "{next_a}"' in persisted


def test_transition_from_mapped_subagent_emits_copilable(tmp_path: Path) -> None:
    """Sub-agente mapeado em _CANONICAL_AGENT_MAP (ex.: 01e→pai) emite handoff
    para a fase seguinte ao seu agente-pai — derivado da SSOT, sem literais."""
    if not auto_handoff._CANONICAL_AGENT_MAP:
        pytest.skip("nenhum sub-agente mapeado na SSOT atual")
    # Prefere chaves com nome completo ("01e-entregavel") a prefixos curtos
    # ("10d") — HandoffSchema valida o formato NN[x]-nome.
    full_named = sorted(
        k for k in auto_handoff._CANONICAL_AGENT_MAP if "-" in k
    ) or sorted(auto_handoff._CANONICAL_AGENT_MAP)
    sub = full_named[-1]
    parent = auto_handoff._CANONICAL_AGENT_MAP[sub]
    parent_pos = _IDS.index(parent)
    if parent_pos + 1 >= len(_IDS):
        pytest.skip("agente-pai é terminal — sem transição externa")
    next_a = _IDS[parent_pos + 1]
    handoff = _make_handoff(previous=sub, next_a=next_a, tmp_path=tmp_path)
    result = emit(
        handoff,
        gates_passed=set(),
        gates_required=set(),
        mode_override="copilable",
        project_path=tmp_path,
    )
    assert isinstance(result, EmitResult)
    assert result.mode == "copilable"
    assert result.handoff_path is not None and result.handoff_path.exists()


# ═══════════════════════════════════════════════════════════════════════
# 12 cenários — gates inegociáveis G01..G12 (CANONICAL_12_GATES)
# ═══════════════════════════════════════════════════════════════════════


@pytest.mark.parametrize("gate_name", sorted(CANONICAL_12_GATES))
def test_gate_humano_obrigatorio_bloqueia(gate_name: str, tmp_path: Path) -> None:
    """Cada um dos 12 gates canônicos, se exigido e não passado, levanta
    GateNotSatisfiedError ANTES de qualquer side-effect (write/invoke/safelog).
    """
    handoff = _make_handoff(previous=_FIRST, next_a=_SECOND, tmp_path=tmp_path)
    with pytest.raises(GateNotSatisfiedError) as exc_info:
        emit(
            handoff,
            gates_passed=set(),                # nenhum gate passado
            gates_required={gate_name},        # mas este é exigido
            mode_override="copilable",
            project_path=tmp_path,
        )
    assert gate_name in exc_info.value.missing
    assert gate_name in exc_info.value.required
    # Side-effect verification: nenhum handoff.json deve ter sido gravado.
    assert list(tmp_path.glob("handoff-*.json")) == []


# ═══════════════════════════════════════════════════════════════════════
# 1 cenário — modo "auto" invoca próximo via Task tool fixture
# ═══════════════════════════════════════════════════════════════════════


def test_mode_auto_invokes_next_agent(tmp_path: Path) -> None:
    """Quando harness_caps.supports_spawn=True + invoke_subagent fornecido,
    modo "auto" chama invoke_subagent e EmitResult.invoked=True.
    """
    invoked: list[tuple[str, Path]] = []

    def fake_invoke(agent_name: str, handoff_path: Path) -> str:
        invoked.append((agent_name, handoff_path))
        return "ok"

    caps = HarnessCapabilities(
        supports_spawn=True,
        harness_name="claude-code",
        invoke_subagent=fake_invoke,
    )
    handoff = _make_handoff(previous=_FIRST, next_a=_SECOND, tmp_path=tmp_path)
    result = emit(
        handoff,
        gates_passed=set(),
        gates_required=set(),
        harness_caps=caps,
        mode_override="auto",
        project_path=tmp_path,
    )
    assert result.mode == "auto"
    assert result.invoked is True
    assert len(invoked) == 1
    assert invoked[0][0] == _SECOND


# ═══════════════════════════════════════════════════════════════════════
# 1 cenário — modo "copilable" produz prompt determinístico (sha256 estável)
# ═══════════════════════════════════════════════════════════════════════


def test_mode_copilable_prompt_deterministic(tmp_path: Path) -> None:
    """Em modo copilable, duas chamadas com o MESMO handoff produzem
    prompt sha256-idêntico (render_copilable_template é determinístico —
    G7 do Block 06).
    """
    # Mesmo handoff → mesma string (re-instanciar duas vezes não basta:
    # created_at/handoff_id divergem). Usamos render_copilable_template
    # diretamente para validar idempotência.
    from helpers.auto_handoff import render_copilable_template

    handoff = _make_handoff(previous=_FIRST, next_a=_SECOND, tmp_path=tmp_path)
    handoff_path = tmp_path / "test.handoff.json"
    s1 = render_copilable_template(handoff, handoff_path, project_path=tmp_path)
    s2 = render_copilable_template(handoff, handoff_path, project_path=tmp_path)
    h1 = hashlib.sha256(s1.encode("utf-8")).hexdigest()
    h2 = hashlib.sha256(s2.encode("utf-8")).hexdigest()
    assert h1 == h2, "render_copilable_template não é determinístico — viola G7/ADR-012"
    # Marker canônico está presente
    assert "PROMPT PARA A PRÓXIMA ETAPA" in s1
    assert "auto-handoff v4.2.0" in s1


# ═══════════════════════════════════════════════════════════════════════
# 1 cenário — #06-Security com block_next_phase=True (score<6.0)
# ═══════════════════════════════════════════════════════════════════════


def test_security_blocks_next_when_score_low(tmp_path: Path) -> None:
    """Quando a fase de auditoria de segurança sinaliza score<6.0 via
    block_next_phase=True, helper levanta BlockedNextPhaseError, NÃO grava
    handoff JSON e NÃO invoca a fase seguinte. Par derivado da SSOT (o
    mecanismo de bloqueio é agnóstico à posição da fase).
    """
    invoked: list[tuple[str, Path]] = []

    def fake_invoke(agent_name: str, handoff_path: Path) -> str:
        invoked.append((agent_name, handoff_path))
        return "ok"

    caps = HarnessCapabilities(
        supports_spawn=True,
        harness_name="claude-code",
        invoke_subagent=fake_invoke,
    )
    blocker, blocked = _ADJACENT[len(_ADJACENT) // 2]
    handoff = _make_handoff(
        previous=blocker,
        next_a=blocked,
        tmp_path=tmp_path,
        block_next=True,
        block_reason="score=5.2 — abaixo do gate 6.0 (G07/ADR-015)",
    )
    with pytest.raises(BlockedNextPhaseError) as exc_info:
        emit(
            handoff,
            gates_passed=set(),
            gates_required=set(),
            harness_caps=caps,
            mode_override="auto",
            project_path=tmp_path,
        )
    assert "score=5.2" in str(exc_info.value)
    # NÃO invocou a fase seguinte
    assert invoked == []
    # NÃO gravou handoff JSON
    assert list(tmp_path.glob("handoff-*.json")) == []


# ═══════════════════════════════════════════════════════════════════════
# Cenário bonus — emit_terminal (#12-Retrospective ADR-018; era #08 — MB-05/ADR-035)
# (não conta para os 25 mínimos; serve como guard-rail extra)
# ═══════════════════════════════════════════════════════════════════════


def test_emit_terminal_does_not_invoke_or_write_handoff(tmp_path: Path) -> None:
    """#12-Retrospective usa emit_terminal — NÃO grava handoff JSON,
    NÃO invoca próximo agente; apenas SafeLog `terminal_event`.
    """
    artifact = tmp_path / "retro.md"
    artifact.write_text("# retro", encoding="utf-8")
    result = emit_terminal(
        run_id=uuid4(),
        summary="Pipeline concluído — todas as lições registradas.",
        artifact_paths=[artifact],
        project_path=tmp_path,
    )
    assert result.mode == "terminal"
    assert result.invoked is False
    assert result.terminal is True
    assert result.handoff_path is None
    assert result.prompt is None
    # Nenhum handoff-*.json gravado (terminal não escreve handoff)
    assert list(tmp_path.glob("handoff-*.json")) == []


# ════════════════════════════════════════════════════════════════════
# v4.4.0 EXTENSION — HandoffSchema externo INALTERADO (cláusula §13.2 +
# ADR-014). NOTA v6.2.0 (MB-8/Lote A, GO gate 4 2026-07-03/04): os 14
# testes intra-orquestrador (5 intra-#10 + 5 intra-#02 + 4 intra-#03)
# saíram JUNTO com os schema-bridges plan/threat/sentinel_orchestrator_state
# (uso zero medido nas 2 pernas — telemetria + grep; descarte híbrido
# ADR-039/ADR-072 → History/schemas-orquestradores-v5/). Os fluxos
# EXTERNOS (cadeia adjacente da SSOT, abaixo) permanecem integrais.
# ════════════════════════════════════════════════════════════════════


# ──────────────────────────────────────────────────────────────────────
# 2 testes fluxo Greenfield estendido (cadeia adjacente completa da SSOT)
# ──────────────────────────────────────────────────────────────────────


def test_e2e_full_adjacent_chain_emits_each_link(tmp_path: Path) -> None:
    """Fluxo Greenfield ESTENDIDO: a cadeia adjacente completa da SSOT emite
    HandoffSchema externo em cada elo (cap 2500 ADR-014 INALTERADO)."""
    for prev, nxt in _ADJACENT:
        sub_dir = tmp_path / f"{prev}-to-{nxt}"
        sub_dir.mkdir()
        handoff = _make_handoff(previous=prev, next_a=nxt, tmp_path=sub_dir)
        result = emit(
            handoff,
            gates_passed=set(),
            gates_required=set(),
            mode_override="copilable",
            project_path=sub_dir,
        )
        assert result.mode == "copilable"
        assert prev in result.prompt
        assert nxt in result.prompt


def test_e2e_emit_chain_handoff_schema_unchanged(tmp_path: Path) -> None:
    """HandoffSchema externo permanece bit-a-bit compatível com v4.2.0.
    Smoke: campos canônicos do baseline são todos válidos."""
    handoff = _make_handoff(previous=_FIRST, next_a=_SECOND, tmp_path=tmp_path)
    # Os 7 campos canônicos do HandoffSchema baseline v4.2.0
    for attr in (
        "run_id",
        "handoff_id",
        "created_at",
        "previous_agent",
        "next_agent",
        "artifact_paths",
        "context_summary",
    ):
        assert hasattr(handoff, attr), f"HandoffSchema sem campo {attr!r}"
    # decision_log existe como campo (não é "campo canônico" novo de v4.4.0)
    assert hasattr(handoff, "decision_log")


# ──────────────────────────────────────────────────────────────────────
# 3 testes backward-compat (cláusula §13.11 OPT-IN POR ROTEAMENTO)
# ──────────────────────────────────────────────────────────────────────


def test_bc_02_modo_simplificado_no_decomp(tmp_path: Path) -> None:
    """Modo Simplificado #02 NÃO invoca 02a/02b/02c/02d.
    Greenfield: handoff 02-threat→03-plan direto (sem schema-bridge)."""
    handoff = _make_handoff(
        previous="02-threat", next_a="03-plan", tmp_path=tmp_path,
    )
    result = emit(
        handoff,
        gates_passed=set(),
        gates_required=set(),
        mode_override="copilable",
        project_path=tmp_path,
    )
    # Nenhum arquivo de sub-agente foi criado (sem decomposição)
    assert list(tmp_path.glob("stride-*.json")) == []
    assert list(tmp_path.glob("owasp-*.json")) == []
    assert list(tmp_path.glob("dread-*.json")) == []
    assert result.mode == "copilable"


def test_bc_03_le_6_sub_planos_no_decomp(tmp_path: Path) -> None:
    """#03-Plan com total_milestone_blocks ≤6 NÃO invoca 03a/03b/03c.
    Fluxo monolítico preservado (R-12 backward-compat)."""
    # Smoke estrutural: handoff 03-plan→04-executor sem schema-bridge
    handoff = _make_handoff(
        previous="03-plan", next_a="04-executor", tmp_path=tmp_path,
    )
    result = emit(
        handoff,
        gates_passed=set(),
        gates_required=set(),
        mode_override="copilable",
        project_path=tmp_path,
    )
    # Nenhum arquivo de sub-agente plan foi criado
    assert list(tmp_path.glob("wbs-*.json")) == []
    assert list(tmp_path.glob("rs-adr-*.json")) == []
    assert list(tmp_path.glob("gate-release.json")) == []
    assert result.mode == "copilable"


def test_bc_optional_phase_skip_justified_does_not_block(tmp_path: Path) -> None:
    """Skip de fases OPCIONAIS (derivadas de SEQUENCE_SPEC) com justificativa
    NÃO bloqueia o ciclo Greenfield. Cláusula §13.11 OPT-IN POR ROTEAMENTO.
    Pares de skip derivados da SSOT: cadeia obrigatória pulando ≥1 opcional."""
    transitions = _skip_pairs()
    if not transitions:
        pytest.skip("SSOT atual não tem fases opcionais — nada a pular")
    for prev, nxt in transitions:
        sub_dir = tmp_path / f"{prev}-to-{nxt}"
        sub_dir.mkdir()
        handoff = _make_handoff(previous=prev, next_a=nxt, tmp_path=sub_dir)
        result = emit(
            handoff,
            gates_passed=set(),
            gates_required=set(),
            mode_override="copilable",
            project_path=sub_dir,
        )
        assert result.mode == "copilable"
