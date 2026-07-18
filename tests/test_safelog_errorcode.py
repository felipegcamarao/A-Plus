"""MB-F (Pipeline A+ v6.0.0 — ADR-051): taxonomia ÚNICA de ErrorCode + bloqueio auditável.

Cobre os 4 passos do bloco 5:
- 5.1 — `test_errorcode_taxonomy_unified`: enum `ErrorCode` ≡ `ERROR_CODES` do SafeLog (lockstep).
- 5.2 — `test_block_path_audit_trail`: `emit()` no bloqueio grava SafeLog `BLOCKED_NEXT_PHASE`
        ANTES de levantar (corrige AT-05/RS-SEG-012 — antes não deixava trilha).
- 5.3 — `test_errorcode_legacy_read_alias`: `read_safelog` normaliza o legado `pipeline_blocked`
        → `BLOCKED_NEXT_PHASE` sem reescrever o JSONL append-only.
- 5.4 — `test_safelog_errorcode`: migração atômica 2 camadas — os 5 códigos legados continuam
        válidos (camada 1) E o código de bloqueio é gravável/coberto (camada 2).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

# engine/ na frente do sys.path (mesmo idioma dos demais testes top-level).
_ENGINE = Path(__file__).resolve().parent.parent / "engine"
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

import pytest  # noqa: E402

from helpers._error_codes import ErrorCode, _LEGACY_ERRORCODE_ALIASES  # noqa: E402
from helpers.safelog import log_execution, read_safelog  # noqa: E402
from schemas.safelog_schema import ERROR_CODES, SafeLogEntry  # noqa: E402


# ─────────────────────────────────────────────────────────────────────
# 5.1 — Taxonomia unificada (SSOT enum ↔ Literal espelhado)
# ─────────────────────────────────────────────────────────────────────

def test_errorcode_taxonomy_unified():
    """ADR-051: o `ERROR_CODES` Literal do SafeLog espelha EXATAMENTE o enum canônico
    `ErrorCode` — uma só taxonomia (lockstep), nem mais nem menos."""
    literal_values = set(ERROR_CODES.__args__)
    enum_values = {e.value for e in ErrorCode}
    assert literal_values == enum_values, (
        "ERROR_CODES (SafeLog) e ErrorCode (handoff) divergiram — migre os DOIS em "
        f"lockstep. só-no-Literal={literal_values - enum_values} "
        f"só-na-enum={enum_values - literal_values}"
    )
    # A união contém ambos os mundos + o código de bloqueio canônico.
    assert {"TIMEOUT", "VALIDATION_FAIL", "LOOP_DETECTED"} <= literal_values  # runtime
    assert {"GATE_NOT_SATISFIED", "PERMISSION_ERROR"} <= literal_values  # handoff
    assert "BLOCKED_NEXT_PHASE" in literal_values  # código de bloqueio (AT-05)


def test_blocking_code_valid_in_safelog_entry():
    """O código de bloqueio é aceito por `SafeLogEntry.error_code` (antes era rejeitado:
    só existia no enum de handoff, não no ERROR_CODES do SafeLog)."""
    entry = SafeLogEntry(
        run_id=uuid4(),
        agent_name="06-security",
        phase="Closing",
        step="auto_handoff_blocked",
        status="failure",
        error_code=ErrorCode.BLOCKED_NEXT_PHASE.value,
    )
    assert entry.error_code == "BLOCKED_NEXT_PHASE"


# ─────────────────────────────────────────────────────────────────────
# 5.2 — Bloqueio de emit() deixa trilha SafeLog auditável (AT-05/RS-SEG-012)
# ─────────────────────────────────────────────────────────────────────

def _minimal_blocked_handoff():
    from schemas.handoff_schema import HandoffSchema, DecisionEntry
    from datetime import datetime, timezone

    return HandoffSchema(
        run_id=uuid4(),
        handoff_id=uuid4(),
        created_at=datetime.now(timezone.utc),
        previous_agent="06-security",
        next_agent="08-staff",
        artifact_paths=[Path("security-report.md")],
        context_summary="score=5.5 < 6.0 — gate de qualidade reprovado, bloqueio do pipeline.",
        decision_log=[
            DecisionEntry(
                timestamp=datetime.now(timezone.utc),
                agent_name="06-security",
                decision="Bloquear handoff: score abaixo do mínimo.",
                reasoning="Score 5.5 < 6.0 (ADR-015) — operador deve revisar antes de avançar.",
            )
        ],
        expected_artifacts=[(Path("staff-review.md"), "StaffReviewSchema")],
        block_next_phase=True,
        block_reason="score<6.0 — score=5.5",
    )


def test_block_path_audit_trail(tmp_path):
    """RS-SEG-012/AT-05: ao bloquear, `emit()` grava UMA entrada SafeLog
    (status=failure, error_code=BLOCKED_NEXT_PHASE) ANTES de levantar
    `BlockedNextPhaseError`. Antes da correção, levantava sem nenhum log."""
    from helpers.auto_handoff import emit, BlockedNextPhaseError

    handoff = _minimal_blocked_handoff()
    with patch("helpers.auto_handoff.log_execution") as mock_log:
        with pytest.raises(BlockedNextPhaseError):
            emit(handoff, gates_passed=[], gates_required=[],
                 project_path=tmp_path, mode_override="copilable")
        mock_log.assert_called_once()
        kwargs = mock_log.call_args.kwargs
        assert kwargs["status"] == "failure"
        assert kwargs["error_code"] == "BLOCKED_NEXT_PHASE"
        assert kwargs["agent_name"] == "06-security"
        # Anti-leak (ADR-006): o block_reason (dado de runtime) NUNCA é logado.
        for v in kwargs.values():
            assert "score<6.0" not in str(v)
        sensitive = {"api_key", "prompt_content", "output_text", "block_reason"}
        assert not (sensitive & set(kwargs.keys()))


def test_block_path_writes_real_safelog_entry(tmp_path):
    """End-to-end: a entrada de bloqueio é de fato gravável/legível como
    `SafeLogEntry` válida (o código de bloqueio passa a validação do schema)."""
    from helpers.auto_handoff import emit, BlockedNextPhaseError

    handoff = _minimal_blocked_handoff()
    # Redireciona o safelog CROSS-PROJETO para tmp via env (sem tocar o real).
    with patch("helpers.auto_handoff.safelog_dir", return_value=tmp_path):
        with pytest.raises(BlockedNextPhaseError):
            emit(handoff, gates_passed=[], gates_required=[],
                 project_path=tmp_path, mode_override="copilable")
    entries, errors = read_safelog(tmp_path)
    assert errors == []
    blocked = [e for e in entries if e.error_code == "BLOCKED_NEXT_PHASE"]
    assert len(blocked) == 1
    assert blocked[0].status == "failure"
    assert blocked[0].agent_name == "06-security"


def test_gate_failure_still_no_safelog(tmp_path):
    """INV-051-06: a correção NÃO regride o path de gate — `GateNotSatisfiedError`
    continua levantando ANTES de qualquer log (comportamento inalterado)."""
    from helpers.auto_handoff import emit, GateNotSatisfiedError

    handoff = _minimal_blocked_handoff().model_copy(update={"block_next_phase": False, "block_reason": None})
    with patch("helpers.auto_handoff.log_execution") as mock_log:
        with pytest.raises(GateNotSatisfiedError):
            emit(handoff, gates_passed=[], gates_required=["G02_threat_model_signoff"],
                 project_path=tmp_path, mode_override="copilable")
        mock_log.assert_not_called()


# ─────────────────────────────────────────────────────────────────────
# 5.3 — Alias de leitura para JSONL legado (append-only nunca reescrito)
# ─────────────────────────────────────────────────────────────────────

def test_errorcode_legacy_read_alias(tmp_path):
    """ADR-051: uma entrada legada com `error_code="pipeline_blocked"` (código
    fantasma que jamais foi válido) é NORMALIZADA na leitura para
    `BLOCKED_NEXT_PHASE`, sem reescrever o arquivo append-only."""
    target = tmp_path / "safelog.jsonl"
    legacy_line = json.dumps({
        "run_id": str(uuid4()),
        "agent_name": "06-security",
        "phase": "Closing",
        "step": "block_legacy",
        "status": "failure",
        "tokens_in": 0, "tokens_out": 0, "latency_ms": 0,
        "artifact_paths": [],
        "error_code": "pipeline_blocked",  # legado free-form
        "timestamp": "2026-05-01T00:00:00+00:00",
        "cost_usd": None,
    })
    raw_before = legacy_line + "\n"
    target.write_text(raw_before, encoding="utf-8")

    entries, errors = read_safelog(tmp_path)
    assert errors == [], f"alias deveria salvar a leitura, mas houve erros: {errors}"
    assert len(entries) == 1
    assert entries[0].error_code == "BLOCKED_NEXT_PHASE"  # normalizado

    # Append-only intocado: o arquivo no disco ainda contém o token legado bruto.
    assert "pipeline_blocked" in target.read_text(encoding="utf-8")
    assert target.read_text(encoding="utf-8") == raw_before


def test_legacy_alias_map_targets_canonical():
    """O alias só mapeia para valores que existem na taxonomia unificada."""
    enum_values = {e.value for e in ErrorCode}
    for legacy, canonical in _LEGACY_ERRORCODE_ALIASES.items():
        assert canonical in enum_values, f"alias {legacy!r}→{canonical!r} fora da taxonomia"
    assert _LEGACY_ERRORCODE_ALIASES["pipeline_blocked"] == "BLOCKED_NEXT_PHASE"


# ─────────────────────────────────────────────────────────────────────
# 5.4 — Migração atômica 2 camadas; bloqueio coberto por teste
# ─────────────────────────────────────────────────────────────────────

def test_safelog_errorcode(tmp_path):
    """Migração atômica 2 camadas (ADR-036):
    - Camada 1 (compat): os 5 códigos SafeLog legados continuam gravando/lendo válidos.
    - Camada 2 (bloqueio): o código de bloqueio canônico grava e relê como entrada válida.
    Ambas convivem no MESMO arquivo append-only — leitura nunca quebra."""
    legacy_codes = ["TIMEOUT", "VALIDATION_FAIL", "LOOP_DETECTED",
                    "TOOL_UNAVAILABLE", "QUOTA_EXCEEDED"]
    run = uuid4()
    # Camada 1 — códigos legados (grandfathered).
    for code in legacy_codes:
        assert log_execution(
            run_id=run, agent_name="05-test", phase="F05", step=f"legacy-{code}",
            status="failure", error_code=code, project_path=tmp_path,
        ) is not None
    # Camada 2 — código de bloqueio canônico no mesmo arquivo.
    assert log_execution(
        run_id=run, agent_name="06-security", phase="Closing", step="block",
        status="failure", error_code=ErrorCode.BLOCKED_NEXT_PHASE.value,
        project_path=tmp_path,
    ) is not None

    entries, errors = read_safelog(tmp_path)
    assert errors == []
    seen = {e.error_code for e in entries}
    assert set(legacy_codes) <= seen  # camada 1 intacta
    assert "BLOCKED_NEXT_PHASE" in seen  # camada 2 — bloqueio coberto
