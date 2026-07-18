"""Testes do helper auto_handoff (Block 06 — Pipeline A+ v4.2.0).

Estrutura por passo do sub-plano:
  6.2 detect_harness_capabilities          → 3 testes
  6.3 render_copilable_template            → 4 testes
  6.4 emit()                                → 8 testes
  6.5 emit_terminal()                       → 3 testes
  6.6 suite consolidada + smoke fixture     → +N (entregamos 18+ no total)

Cobertura alvo ≥ 90% (DoD-06.3). Suite usa `tmp_path` para isolamento,
monkeypatch para env vars e mock para SafeLog quando aplicável.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

# Garante que `helpers/` e `schemas/` estejam no sys.path (mesmo padrão dos
# testes existentes em helpers/tests/test__validate_handoff.py etc.)
_HELPERS_DIR = Path(__file__).resolve().parent.parent
_AGENTS_MEMORY_DIR = _HELPERS_DIR.parent
for _p in (str(_AGENTS_MEMORY_DIR), str(_HELPERS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from helpers.auto_handoff import (  # noqa: E402
    CANONICAL_12_GATES,
    BlockedNextPhaseError,
    ErrorCode,
    GateNotSatisfiedError,
    HarnessCapabilities,
    _canonical_agent_name,
    _resolve_mode,
    detect_harness_capabilities,
    emit,
    emit_terminal,
    render_copilable_template,
)
import helpers.auto_handoff as _auto_handoff_mod  # noqa: E402
from schemas.handoff_schema import (  # noqa: E402
    DecisionEntry,
    EmitResult,
    HandoffSchema,
)


# ─────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────

@pytest.fixture
def _clean_env(monkeypatch):
    """Limpa todas as env vars que afetam detect_harness e _resolve_mode."""
    for var in (
        "CLAUDE_CODE",
        "ANTHROPIC_AGENT_SDK",
        "COPILOT_AGENT_MODE",
        "PIPELINE_HANDOFF_MODE",
        "MCP_SERVERS",
    ):
        monkeypatch.delenv(var, raising=False)
    return monkeypatch


@pytest.fixture
def minimal_handoff(tmp_path) -> HandoffSchema:
    """HandoffSchema mínimo válido para emit/render — usa schema Block 05."""
    artifact_file = tmp_path / "escopo.md"
    artifact_file.write_text("# escopo dummy\n", encoding="utf-8")
    return HandoffSchema(
        run_id=uuid4(),
        handoff_id=uuid4(),
        created_at=__import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ),
        previous_agent="01-Brainstorm",
        next_agent="02-Threat",
        is_terminal=False,
        artifact_paths=[artifact_file],
        context_summary="entrega ok — escopo unificado v0.3 fechado",
        decision_log=[
            DecisionEntry(
                timestamp=__import__("datetime").datetime.now(
                    __import__("datetime").timezone.utc
                ),
                agent_name="01-Brainstorm",
                decision="adotar template H para gate de satisfação extrema",
                reasoning="cobertura 23/23 + R-INV preserva humano-no-loop",
            )
        ],
        expected_artifacts=[(artifact_file, "EscopoSchema")],
        block_next_phase=False,
        block_reason=None,
        safe_to_skip=[],
        invocation_mode="copilable",
        copilable_prompt=None,
    )


# ─────────────────────────────────────────────────────────────────────
# 6.2 — detect_harness_capabilities (3 testes)
# ─────────────────────────────────────────────────────────────────────

def test_detect_harness_claude_code_env_var(_clean_env):
    _clean_env.setenv("CLAUDE_CODE", "1")
    caps = detect_harness_capabilities()
    assert caps.harness_name == "claude-code"
    # supports_spawn depende de _probe_task_tool — pode ser True ou False
    # dependendo do ambiente; o que importa é que a detecção pegou env var.
    assert isinstance(caps.supports_spawn, bool)


def test_detect_harness_fallback_unknown(_clean_env, tmp_path, monkeypatch):
    # Sem env vars (já limpo por _clean_env) + cwd em tmp_path (sem markers)
    monkeypatch.chdir(tmp_path)
    # Forçar HOME para tmp_path para não bater em ~/.claude/claude.json real
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))  # Windows
    caps = detect_harness_capabilities()
    assert caps.harness_name == "unknown"
    assert caps.supports_spawn is False
    assert caps.invoke_subagent is None


def test_detect_harness_copilot_marker(_clean_env, tmp_path, monkeypatch):
    marker = tmp_path / ".copilot-agent-marker"
    marker.write_text("", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    caps = detect_harness_capabilities()
    assert caps.harness_name == "copilot"
    assert caps.supports_spawn is False


# ─────────────────────────────────────────────────────────────────────
# 6.3 — render_copilable_template (4 testes)
# ─────────────────────────────────────────────────────────────────────

def test_render_copilable_template_contains_all_required_fields(
    minimal_handoff, tmp_path
):
    handoff_path = tmp_path / "handoff.json"
    rendered = render_copilable_template(minimal_handoff, handoff_path)
    assert "01-Brainstorm" in rendered
    assert "02-Threat" in rendered
    assert str(minimal_handoff.run_id) in rendered
    assert str(handoff_path) in rendered
    assert "entrega ok" in rendered  # context_summary substring
    # Decision bullet (decision text)
    assert "template H" in rendered


def test_render_copilable_template_zero_drift_across_calls(
    minimal_handoff, tmp_path
):
    handoff_path = tmp_path / "handoff.json"
    s1 = render_copilable_template(minimal_handoff, handoff_path)
    s2 = render_copilable_template(minimal_handoff, handoff_path)
    h1 = hashlib.sha256(s1.encode("utf-8")).hexdigest()
    h2 = hashlib.sha256(s2.encode("utf-8")).hexdigest()
    assert h1 == h2, "render deve ser determinístico (sha256 igual)"


def test_render_includes_handoff_path_for_followup_load(minimal_handoff, tmp_path):
    handoff_path = tmp_path / "handoff-deep.json"
    rendered = render_copilable_template(minimal_handoff, handoff_path)
    # Garante que o caminho aparece em formato carregável pelo próximo agente
    assert str(handoff_path) in rendered
    assert "model_validate_json" in rendered  # instrução de validação


def test_token_budget_within_2500(minimal_handoff, tmp_path):
    handoff_path = tmp_path / "handoff.json"
    rendered = render_copilable_template(minimal_handoff, handoff_path)
    approx_tokens = len(rendered) // 4
    assert approx_tokens <= 2500, (
        f"prompt copilable estourou ADR-014 token budget: "
        f"~{approx_tokens} tk (cap=2500)"
    )


# ─────────────────────────────────────────────────────────────────────
# 6.4 — emit() (8 testes)
# ─────────────────────────────────────────────────────────────────────

def test_emit_validates_handoff_schema_strict(minimal_handoff, tmp_path):
    # Re-validação Pydantic é defesa em profundidade; passar handoff válido
    # deve funcionar (sem extra_field, pois HandoffSchema já tem extra=forbid).
    result = emit(
        minimal_handoff,
        gates_passed=[],
        gates_required=[],
        project_path=tmp_path,
        mode_override="copilable",
    )
    assert isinstance(result, EmitResult)
    assert result.mode == "copilable"


def test_emit_writes_handoff_json_to_project_path(minimal_handoff, tmp_path):
    result = emit(
        minimal_handoff,
        gates_passed=[],
        gates_required=[],
        project_path=tmp_path,
        mode_override="copilable",
    )
    assert result.handoff_path is not None
    assert result.handoff_path.exists()
    # Parse-back: arquivo gravado é válido pelo schema canônico
    raw = result.handoff_path.read_text(encoding="utf-8")
    parsed = HandoffSchema.model_validate_json(raw)
    assert parsed.run_id == minimal_handoff.run_id
    assert parsed.previous_agent == "01-Brainstorm"


def test_emit_invokes_safelog_log_execution(minimal_handoff, tmp_path):
    with patch("helpers.auto_handoff.log_execution") as mock_log:
        mock_log.return_value = MagicMock()
        emit(
            minimal_handoff,
            gates_passed=[],
            gates_required=[],
            project_path=tmp_path,
            mode_override="copilable",
        )
        assert mock_log.called
        call_kwargs = mock_log.call_args.kwargs
        # Whitelist verificada: campos esperados presentes
        assert call_kwargs["run_id"] == minimal_handoff.run_id
        # _canonical_agent_name normaliza "01-Brainstorm" → "01-brainstorm" (ADR-006)
        assert call_kwargs["agent_name"] == "01-brainstorm"
        assert call_kwargs["phase"] == "Closing"
        assert call_kwargs["step"] == "auto_handoff_emit"
        assert call_kwargs["status"] == "success"


def test_emit_raises_gate_not_satisfied_error_with_list(minimal_handoff, tmp_path):
    required = [
        "G01_brainstorm_satisfaction_23_23",
        "G02_threat_model_signoff",
        "G03_plan_dod_18_18",
    ]
    passed = ["G01_brainstorm_satisfaction_23_23"]
    with pytest.raises(GateNotSatisfiedError) as exc_info:
        emit(
            minimal_handoff,
            gates_passed=passed,
            gates_required=required,
            project_path=tmp_path,
            mode_override="copilable",
        )
    assert exc_info.value.missing == [
        "G02_threat_model_signoff",
        "G03_plan_dod_18_18",
    ]
    assert exc_info.value.required == required


def test_emit_blocks_when_block_next_phase_true(minimal_handoff, tmp_path):
    minimal_handoff = minimal_handoff.model_copy(
        update={
            "block_next_phase": True,
            "block_reason": "Sentinel score 5.5 < 6.0 (G06 reprovado)",
        }
    )
    with pytest.raises(BlockedNextPhaseError) as exc_info:
        emit(
            minimal_handoff,
            gates_passed=[],
            gates_required=[],
            project_path=tmp_path,
            mode_override="copilable",
        )
    assert "Sentinel score" in str(exc_info.value)


# ─────────────────────────────────────────────────────────────────────
# F10 (MB-10 / 10.2) — Enum ErrorCode canônico
# ─────────────────────────────────────────────────────────────────────

def test_error_code_enum_unified_taxonomy():
    """ErrorCode é a taxonomia ÚNICA (MB-F/ADR-051): 4 diagnósticos de handoff (F10)
    + 4 modos de runtime do SafeLog absorvidos (VALIDATION_FAIL compartilhado) = 8."""
    assert {c.value for c in ErrorCode} == {
        # Fluxo de handoff (F10):
        "GATE_NOT_SATISFIED",
        "VALIDATION_FAIL",
        "BLOCKED_NEXT_PHASE",
        "PERMISSION_ERROR",
        # Runtime do SafeLog (ADR-006) absorvidos na unificação:
        "TIMEOUT",
        "LOOP_DETECTED",
        "TOOL_UNAVAILABLE",
        "QUOTA_EXCEEDED",
    }
    # Herda de str → membro É a própria string (comparação direta sem .value).
    assert ErrorCode.GATE_NOT_SATISFIED == "GATE_NOT_SATISFIED"
    assert isinstance(ErrorCode.VALIDATION_FAIL, str)
    # BLOCKED_NEXT_PHASE é o código de bloqueio canônico (substitui pipeline_blocked).
    assert ErrorCode.BLOCKED_NEXT_PHASE == "BLOCKED_NEXT_PHASE"


def test_error_code_exported_in_all():
    """ErrorCode é exportado em __all__ (API pública do helper, F10)."""
    assert "ErrorCode" in _auto_handoff_mod.__all__


def test_gate_not_satisfied_error_code():
    """GateNotSatisfiedError.error_code == GATE_NOT_SATISFIED (instância e via emit)."""
    exc = GateNotSatisfiedError(missing=["G02_threat_model_signoff"], required=["G02_threat_model_signoff"])
    assert exc.error_code is ErrorCode.GATE_NOT_SATISFIED
    # __init__ inalterado: missing/required continuam acessíveis.
    assert exc.missing == ["G02_threat_model_signoff"]
    assert exc.required == ["G02_threat_model_signoff"]


def test_blocked_next_phase_error_code():
    """BlockedNextPhaseError.error_code == BLOCKED_NEXT_PHASE (assinatura intacta)."""
    exc = BlockedNextPhaseError("handoff.block_next_phase=True — motivo: x")
    assert exc.error_code is ErrorCode.BLOCKED_NEXT_PHASE
    assert "block_next_phase" in str(exc)


def test_emit_gate_error_carries_error_code(minimal_handoff, tmp_path):
    """A exceção levantada por emit() carrega o .error_code canônico (diagnóstico padronizado)."""
    with pytest.raises(GateNotSatisfiedError) as exc_info:
        emit(
            minimal_handoff,
            gates_passed=[],
            gates_required=["G02_threat_model_signoff"],
            project_path=tmp_path,
            mode_override="copilable",
        )
    assert exc_info.value.error_code is ErrorCode.GATE_NOT_SATISFIED


def test_emit_block_error_carries_error_code(minimal_handoff, tmp_path):
    """A exceção de block_next_phase levantada por emit() carrega .error_code canônico."""
    blocked = minimal_handoff.model_copy(
        update={"block_next_phase": True, "block_reason": "Sentinel score 5.5 < 6.0"}
    )
    with pytest.raises(BlockedNextPhaseError) as exc_info:
        emit(
            blocked,
            gates_passed=[],
            gates_required=[],
            project_path=tmp_path,
            mode_override="copilable",
        )
    assert exc_info.value.error_code is ErrorCode.BLOCKED_NEXT_PHASE


def test_emit_permission_error_carries_error_code(minimal_handoff, tmp_path, monkeypatch):
    """I/O com PermissionError em emit(): MESMA exceção propaga (comportamento
    inalterado) + .error_code=PERMISSION_ERROR anexado (F10 — diagnóstico padronizado)."""
    def _boom(self, *args, **kwargs):
        raise PermissionError("acesso negado (simulado)")

    monkeypatch.setattr(Path, "write_text", _boom)
    with pytest.raises(PermissionError) as exc_info:
        emit(
            minimal_handoff,
            gates_passed=[],
            gates_required=[],
            project_path=tmp_path,
            mode_override="copilable",
        )
    assert getattr(exc_info.value, "error_code", None) is ErrorCode.PERMISSION_ERROR


def test_emit_gate_failure_does_not_write_safelog(minimal_handoff, tmp_path):
    """SEG-MIG-04: o auto_handoff.ErrorCode NUNCA chega ao SafeLog — emit() levanta
    GateNotSatisfiedError ANTES do passo de log (log_execution só roda no sucesso).
    Confirma que nenhuma entrada de log é emitida na falha de gate."""
    with patch("helpers.auto_handoff.log_execution") as mock_log:
        with pytest.raises(GateNotSatisfiedError):
            emit(
                minimal_handoff,
                gates_passed=[],
                gates_required=["G02_threat_model_signoff"],
                project_path=tmp_path,
                mode_override="copilable",
            )
        mock_log.assert_not_called()


def test_emit_safelog_no_leak_credentials(minimal_handoff, tmp_path):
    """Anti-leak: log_execution NUNCA é chamado com api_key/prompt_content/output_text."""
    with patch("helpers.auto_handoff.log_execution") as mock_log:
        mock_log.return_value = MagicMock()
        emit(
            minimal_handoff,
            gates_passed=[],
            gates_required=[],
            project_path=tmp_path,
            mode_override="copilable",
        )
        # Verifica que NENHUM kwarg sensível foi passado
        sensitive_keys = {"api_key", "prompt_content", "output_text"}
        for call in mock_log.call_args_list:
            kwargs = call.kwargs
            assert not (sensitive_keys & set(kwargs.keys())), (
                f"SafeLog leak detected: {sensitive_keys & set(kwargs.keys())}"
            )


def test_emit_hybrid_mode_writes_both_invoke_and_prompt(minimal_handoff, tmp_path):
    fake_invoker = MagicMock(return_value="ok")
    fake_caps = HarnessCapabilities(
        supports_spawn=True,
        harness_name="claude-code",
        invoke_subagent=fake_invoker,
        mcp_available=False,
    )
    result = emit(
        minimal_handoff,
        gates_passed=[],
        gates_required=[],
        project_path=tmp_path,
        harness_caps=fake_caps,
        mode_override="hybrid",
    )
    assert result.mode == "hybrid"
    assert result.prompt is not None  # copilable render presente
    assert result.invoked is True
    assert fake_invoker.called


def test_pipeline_handoff_mode_override_takes_precedence(
    _clean_env, minimal_handoff, tmp_path
):
    _clean_env.setenv("PIPELINE_HANDOFF_MODE", "copilable")
    fake_invoker = MagicMock(return_value="ok")
    fake_caps = HarnessCapabilities(
        supports_spawn=True,  # caps diria "auto"
        harness_name="claude-code",
        invoke_subagent=fake_invoker,
    )
    # Sem mode_override explícito → env var deve dominar caps
    result = emit(
        minimal_handoff,
        gates_passed=[],
        gates_required=[],
        project_path=tmp_path,
        harness_caps=fake_caps,
    )
    assert result.mode == "copilable"
    assert fake_invoker.called is False


# ─────────────────────────────────────────────────────────────────────
# 6.5 — emit_terminal (3 testes)
# ─────────────────────────────────────────────────────────────────────

def test_emit_terminal_does_not_invoke_next_agent(tmp_path):
    """detect_harness_capabilities NÃO é chamado em emit_terminal (sem spawn)."""
    with patch("helpers.auto_handoff.detect_harness_capabilities") as mock_detect:
        result = emit_terminal(
            run_id=uuid4(),
            summary="retro fechada — antipatterns canonizados",
            artifact_paths=[tmp_path / "retro.md"],
            project_path=tmp_path,
        )
        mock_detect.assert_not_called()
    assert result.mode == "terminal"
    assert result.handoff_path is None
    assert result.invoked is False
    assert result.terminal is True


def test_emit_terminal_writes_terminal_event_to_safelog(tmp_path):
    with patch("helpers.auto_handoff.log_execution") as mock_log:
        mock_log.return_value = MagicMock()
        emit_terminal(
            run_id=uuid4(),
            summary="retro fechada",
            artifact_paths=[tmp_path / "retro.md"],
            project_path=tmp_path,
        )
        assert mock_log.called
        kwargs = mock_log.call_args.kwargs
        assert kwargs["step"] == "terminal_event"
        # Literal canônico SafeLogEntry — lowercase com hífen (ADR-006).
        # MB-05 (ADR-035): terminal renumerado (era #08) → 12-retrospective.
        assert kwargs["agent_name"] == "12-retrospective"
        assert kwargs["status"] == "success"


def test_emit_terminal_does_not_write_handoff_json(tmp_path):
    emit_terminal(
        run_id=uuid4(),
        summary="retro fechada",
        artifact_paths=[tmp_path / "retro.md"],
        project_path=tmp_path,
    )
    handoff_files = list(tmp_path.glob("handoff-*.json"))
    assert handoff_files == [], (
        f"emit_terminal NÃO deve gravar handoff-*.json (encontrados: {handoff_files})"
    )


# ─────────────────────────────────────────────────────────────────────
# 6.6 — Suite consolidada extra (smoke + edge cases)
# ─────────────────────────────────────────────────────────────────────

def test_emit_terminal_rejects_empty_summary(tmp_path):
    with pytest.raises(ValueError, match="summary"):
        emit_terminal(
            run_id=uuid4(),
            summary="   ",
            artifact_paths=[tmp_path / "x.md"],
            project_path=tmp_path,
        )


def test_emit_terminal_rejects_empty_artifact_paths(tmp_path):
    with pytest.raises(ValueError, match="artifact_paths"):
        emit_terminal(
            run_id=uuid4(),
            summary="resumo válido",
            artifact_paths=[],
            project_path=tmp_path,
        )


def test_resolve_mode_precedence_env_over_caps(_clean_env):
    _clean_env.setenv("PIPELINE_HANDOFF_MODE", "hybrid")
    caps = HarnessCapabilities(
        supports_spawn=True,
        harness_name="claude-code",
        invoke_subagent=lambda _a, _p: "ok",
    )
    assert _resolve_mode(None, caps) == "hybrid"


def test_resolve_mode_fallback_when_no_env_no_spawn(_clean_env):
    caps = HarnessCapabilities(
        supports_spawn=False, harness_name="unknown", invoke_subagent=None
    )
    assert _resolve_mode(None, caps) == "copilable"


def test_resolve_mode_auto_when_caps_support_spawn(_clean_env):
    """_resolve_mode retorna "auto" quando caps.supports_spawn=True + invoke_subagent
    presente e sem override/env (ramo not-coberto)."""
    caps = HarnessCapabilities(
        supports_spawn=True,
        harness_name="claude-code",
        invoke_subagent=lambda _a, _p: "ok",
    )
    assert _resolve_mode(None, caps) == "auto"


def test_detect_harness_anthropic_sdk_env(_clean_env):
    """Ramo 'anthropic-sdk' via env var ANTHROPIC_AGENT_SDK=1."""
    _clean_env.setenv("ANTHROPIC_AGENT_SDK", "1")
    caps = detect_harness_capabilities()
    assert caps.harness_name == "anthropic-sdk"


def test_detect_harness_copilot_env(_clean_env):
    """Ramo 'copilot' via env var COPILOT_AGENT_MODE=1 (supports_spawn=False)."""
    _clean_env.setenv("COPILOT_AGENT_MODE", "1")
    caps = detect_harness_capabilities()
    assert caps.harness_name == "copilot"
    assert caps.supports_spawn is False
    assert caps.invoke_subagent is None


def test_detect_harness_claude_marker_file(_clean_env, tmp_path, monkeypatch):
    """Ramo claude-code via marker file ~/.claude/claude.json."""
    fake_home = tmp_path / "homedir"
    fake_home.mkdir()
    (fake_home / ".claude").mkdir()
    (fake_home / ".claude" / "claude.json").write_text("{}", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(Path, "home", lambda: fake_home)
    caps = detect_harness_capabilities()
    assert caps.harness_name == "claude-code"
    assert caps.supports_spawn is False


def test_emit_auto_mode_fallback_to_copilable_when_invoke_none(
    minimal_handoff, tmp_path
):
    """mode=auto + caps.invoke_subagent=None → warning + fallback automático para copilable."""
    fake_caps = HarnessCapabilities(
        supports_spawn=False,  # forçando invoke_subagent=None
        harness_name="unknown",
        invoke_subagent=None,
    )
    with pytest.warns(RuntimeWarning, match="fallback para copilable"):
        result = emit(
            minimal_handoff,
            gates_passed=[],
            gates_required=[],
            project_path=tmp_path,
            harness_caps=fake_caps,
            mode_override="auto",
        )
    assert result.mode == "copilable"  # fallback ativado
    assert result.prompt is not None


def test_emit_auto_mode_raises_runtime_error_when_invoke_fails(
    minimal_handoff, tmp_path
):
    """mode=auto puro + invoke_subagent retorna 'fail' → RuntimeError."""
    fake_invoker = MagicMock(return_value="fail")
    fake_caps = HarnessCapabilities(
        supports_spawn=True,
        harness_name="claude-code",
        invoke_subagent=fake_invoker,
    )
    with pytest.raises(RuntimeError, match="invoke_subagent retornou 'fail'"):
        emit(
            minimal_handoff,
            gates_passed=[],
            gates_required=[],
            project_path=tmp_path,
            harness_caps=fake_caps,
            mode_override="auto",
        )


def test_emit_hybrid_mode_with_invoke_fail_sets_error_field(
    minimal_handoff, tmp_path
):
    """mode=hybrid + invoke_subagent retorna 'fail' → EmitResult.error preenchido,
    prompt copilable disponível, sem RuntimeError."""
    fake_invoker = MagicMock(return_value="fail")
    fake_caps = HarnessCapabilities(
        supports_spawn=True,
        harness_name="claude-code",
        invoke_subagent=fake_invoker,
    )
    result = emit(
        minimal_handoff,
        gates_passed=[],
        gates_required=[],
        project_path=tmp_path,
        harness_caps=fake_caps,
        mode_override="hybrid",
    )
    assert result.error is not None and "fail" in result.error
    assert result.prompt is not None
    assert result.invoked is False


def test_emit_uses_env_project_path_when_arg_omitted(
    _clean_env, minimal_handoff, tmp_path
):
    """_resolve_project_path: env PIPELINE_PROJECT_PATH usado quando arg=None."""
    _clean_env.setenv("PIPELINE_PROJECT_PATH", str(tmp_path))
    _clean_env.setenv("PIPELINE_HANDOFF_MODE", "copilable")
    result = emit(
        minimal_handoff,
        gates_passed=[],
        gates_required=[],
        project_path=None,  # explicit None → env fallback
    )
    assert result.handoff_path is not None
    assert tmp_path in result.handoff_path.parents


@pytest.mark.parametrize(
    "input_name,expected",
    [
        ("01-Brainstorm", "01-brainstorm"),
        ("06-Security-Agent", "06-security"),
        # MB-05 (ADR-035): cauda renumerada linear + subagentes Sentinel 10a-d.
        ("#12-Retrospective", "12-retrospective"),
        ("10-Sentinel-Agent", "10-sentinel"),
        ("10a-inventario", "10-sentinel"),       # subagente Sentinel via _CANONICAL_AGENT_MAP
        ("10d-score-comparativo", "10-sentinel"),
        ("11-review", "11-review"),
        ("12-retrospective", "12-retrospective"),
        ("00-brief", "00-brief"),
        ("xyz-unknown", "xyz-unknown"),  # passthrough quando não-canônico
    ],
)
def test_canonical_agent_name_normalization(input_name, expected):
    assert _canonical_agent_name(input_name) == expected


def test_emit_writes_real_safelog_entry_when_unmocked(
    _clean_env, minimal_handoff, tmp_path, crossproject_safelog_dir
):
    """Smoke fim-a-fim REAL: log_execution não-mockado deve gravar entry
    válida em safelog.jsonl (rejeita silenciosamente se agent_name não-canônico).
    Pega regressão se _canonical_agent_name quebrar.

    MB-03 (ADR-041 — gap #3): o safelog é CROSS-PROJETO → `safelog_dir()` (aqui
    redirecionado por `crossproject_safelog_dir`), DESACOPLADO do project_path do
    handoff. A entrada aparece SOMENTE no safelog cross-projeto — NUNCA em
    `tmp_path/safelog.jsonl` (que é a pasta do projeto).
    """
    _clean_env.setenv("PIPELINE_HANDOFF_MODE", "copilable")
    result = emit(
        minimal_handoff,
        gates_passed=[],
        gates_required=[],
        project_path=tmp_path,
    )
    assert result.mode == "copilable"
    # gap #3 corrigido: NENHUM safelog na pasta do projeto.
    assert not (tmp_path / "safelog.jsonl").exists(), (
        "gap #3: emit NÃO deve gerar safelog.jsonl dentro da pasta do projeto"
    )
    # A entrada aparece no safelog CROSS-PROJETO (safelog_dir() redirecionado).
    safelog = crossproject_safelog_dir / "safelog.jsonl"
    assert safelog.exists(), "safelog.jsonl deve ter sido criado em safelog_dir() (cross-projeto)"
    lines = safelog.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) >= 1, "ao menos 1 entry deve ter sido gravada"
    payload = json.loads(lines[-1])
    assert payload["agent_name"] == "01-brainstorm"  # canonical literal
    assert payload["step"] == "auto_handoff_emit"
    assert payload["status"] == "success"


def test_emit_no_local_safelog(_clean_env, minimal_handoff, tmp_path, crossproject_safelog_dir):
    """GR-V52-04 (gap #3): emit/emit_terminal NÃO geram safelog dentro da pasta
    do projeto; a entrada aparece SOMENTE no safelog cross-projeto (safelog_dir()).

    Prova binária do desacople: o handoff JSON roteia para a pasta do projeto,
    mas o safelog é telemetria CROSS-PROJETO (engine/safelog.jsonl).
    """
    _clean_env.setenv("PIPELINE_HANDOFF_MODE", "copilable")
    # (a) emit
    result = emit(
        minimal_handoff,
        gates_passed=[],
        gates_required=[],
        project_path=tmp_path,
    )
    assert result.handoff_path is not None and result.handoff_path.exists()
    assert not (tmp_path / "safelog.jsonl").exists(), (
        "gap #3: emit vazou safelog.jsonl na pasta do projeto"
    )
    assert (crossproject_safelog_dir / "safelog.jsonl").exists(), (
        "entrada do emit deve estar no safelog cross-projeto"
    )
    # (b) emit_terminal
    proj2 = tmp_path / "proj-terminal"
    proj2.mkdir()
    emit_terminal(
        run_id=uuid4(),
        summary="retro fechada — smoke gap #3",
        artifact_paths=[proj2 / "retrospective.md"],
        project_path=proj2,
    )
    assert not (proj2 / "safelog.jsonl").exists(), (
        "gap #3: emit_terminal vazou safelog.jsonl na pasta do projeto"
    )
    # entrada terminal também no cross-projeto
    entries = (crossproject_safelog_dir / "safelog.jsonl").read_text(encoding="utf-8")
    assert "terminal_event" in entries


def test_smoke_real_in_fixture_project(tmp_path, _clean_env, minimal_handoff):
    """Smoke fim-a-fim: PIPELINE_HANDOFF_MODE=copilable produz handoff JSON
    + prompt bit-a-bit determinístico carregável pelo próximo agente.
    """
    _clean_env.setenv("PIPELINE_HANDOFF_MODE", "copilable")
    result = emit(
        minimal_handoff,
        gates_passed=[],
        gates_required=[],
        project_path=tmp_path,
    )
    assert result.mode == "copilable"
    assert result.handoff_path is not None and result.handoff_path.exists()
    assert result.prompt is not None and "PROMPT PARA A PRÓXIMA ETAPA" in result.prompt
    # Reload handoff JSON e valida
    loaded = HandoffSchema.model_validate_json(
        result.handoff_path.read_text(encoding="utf-8")
    )
    assert loaded.previous_agent == minimal_handoff.previous_agent
    assert loaded.next_agent == minimal_handoff.next_agent
