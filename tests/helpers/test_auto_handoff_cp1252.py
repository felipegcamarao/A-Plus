"""Testes de regressão RS-HAN-001 / AT-09 — entrega encoding-safe do prompt
copilável de handoff (fix crash cp1252).

Pipeline A+ v5.3.0 — MB-02 (#04-Executor).

Defeito P0 (confirmado em runtime): com require_user_confirmation=True
(mode=copilable, sem auto-spawn) o emit() RETORNA o prompt em EmitResult.prompt,
mas o `print()` do COPILABLE_TEMPLATE (chars de moldura ═─ + acentos PT-BR)
CRASHA em console Windows cp1252 (UnicodeEncodeError) → o operador fica SEM o
prompt e o gate manual R-03 (transição copilável) trava.

Cobertura:
  - Controle POSITIVO: o template cru crasha ao encodar em cp1252 (documenta o defeito).
  - Controle NEGATIVO (pós-fix): deliver_prompt entrega o prompt para um stream
    cp1252 SEM UnicodeEncodeError (fallback ASCII determinístico).
  - UTF-8: deliver_prompt preserva moldura/acentos integralmente quando o stream
    suporta UTF-8 (reconfigure).
  - R-04 (SSOT): deliver_prompt consome o prompt JÁ renderizado por
    render_copilable_template — NÃO há segunda cópia do texto do template.
  - Anti-leak (ADR-006): a saída entregue não contém api_key/prompt_content/segredo.
  - E2E: emit(deliver=True) em mode=copilable entrega o prompt encoding-safe em
    stream cp1252 sem crash; deliver=False é net-zero (nada escrito).
"""
from __future__ import annotations

import io
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

# Garante helpers/ e schemas/ no sys.path (mesmo padrão dos demais testes).
_HELPERS_DIR = Path(__file__).resolve().parent.parent
_AGENTS_MEMORY_DIR = _HELPERS_DIR.parent
for _p in (str(_AGENTS_MEMORY_DIR), str(_HELPERS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from helpers.auto_handoff import (  # noqa: E402
    COPILABLE_TEMPLATE,
    _ascii_safe,
    deliver_prompt,
    emit,
    render_copilable_template,
)
from schemas.handoff_schema import DecisionEntry, HandoffSchema  # noqa: E402


class _LegacyCp1252Stream(io.TextIOWrapper):
    """Simula um console Windows cp1252 LEGADO que NÃO consegue passar a UTF-8.

    Modela o pior caso do AT-09: o sink só encoda cp1252/strict e `reconfigure`
    para UTF-8 falha (como num cmd.exe legado com PYTHONIOENCODING=cp1252).
    Escrever um char não-cp1252 levanta UnicodeEncodeError → exercita o fallback
    ASCII determinístico de deliver_prompt.
    """

    def reconfigure(self, *args, **kwargs):  # type: ignore[override]
        if kwargs.get("encoding") or args:
            raise OSError("console legado: reconfigure de encoding não suportado")
        return None


def _cp1252_stream() -> _LegacyCp1252Stream:
    """stdout cp1252/strict legado (reconfigure→UTF-8 indisponível)."""
    return _LegacyCp1252Stream(io.BytesIO(), encoding="cp1252", errors="strict")


def _utf8_stream() -> io.TextIOWrapper:
    """stdout texto UTF-8 (não-reconfigurável de fábrica precisa reconfigure ok)."""
    return io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="strict")


from tests.factories import make_decision_entry, make_handoff  # noqa: E402


def _make_handoff(**overrides) -> HandoffSchema:
    artifact = Path("/tmp/escopo.md")
    defaults = dict(
        artifact_paths=[artifact],
        context_summary="entrega ok — escopo unificado validado com acentuação çãé",
        decision_log=[
            make_decision_entry(
                decision="adotar gate de satisfação extrema", reasoning="r" * 30
            )
        ],
        expected_artifacts=[(artifact, "ThreatModelSchema")],
    )
    defaults.update(overrides)
    return make_handoff(**defaults)


# ─────────────────────────────────────────────────────────────────────
# Controle POSITIVO — o template cru crasha em cp1252 (documenta o defeito)
# ─────────────────────────────────────────────────────────────────────

def test_raw_template_crashes_on_cp1252_positive_control():
    """O COPILABLE_TEMPLATE cru NÃO encoda em cp1252 (chars de moldura ═─).

    Controle positivo: prova que o defeito AT-09 é real — `print()` ingênuo do
    template em console cp1252 crasharia com UnicodeEncodeError.
    """
    with pytest.raises(UnicodeEncodeError):
        COPILABLE_TEMPLATE.encode("cp1252")


def test_rendered_prompt_crashes_on_cp1252_positive_control():
    """O prompt renderizado (real) também crasha em cp1252 — defeito ponta-a-ponta."""
    handoff = _make_handoff()
    rendered = render_copilable_template(handoff, Path("/tmp/h.json"))
    stream = _cp1252_stream()
    with pytest.raises(UnicodeEncodeError):
        stream.write(rendered)
        stream.flush()


# ─────────────────────────────────────────────────────────────────────
# Controle NEGATIVO (pós-fix) — deliver_prompt entrega sem crash em cp1252
# ─────────────────────────────────────────────────────────────────────

def test_deliver_prompt_no_crash_on_cp1252_stream():
    """deliver_prompt entrega o prompt para um stream cp1252 SEM UnicodeEncodeError.

    Controle negativo de RS-HAN-001: o fix garante a entrega; o stream cp1252
    recebe a versão ASCII-safe (moldura → '='/'-'), nunca crasha.
    """
    handoff = _make_handoff()
    rendered = render_copilable_template(handoff, Path("/tmp/h.json"))
    stream = _cp1252_stream()

    written = deliver_prompt(rendered, stream=stream)  # não deve levantar

    # Conteúdo essencial entregue (título + agentes), em ASCII puro.
    assert "PROMPT PARA A PR" in written
    assert "02-Threat" in written
    written.encode("cp1252")  # prova: a saída entregue ENCODA em cp1252
    # E o buffer físico do stream recebeu bytes válidos cp1252.
    raw = stream.buffer.getvalue()
    assert b"PROMPT PARA A PR" in raw


def test_deliver_prompt_utf8_preserves_frame_chars():
    """Em stream UTF-8, deliver_prompt preserva a moldura/acentos integralmente."""
    handoff = _make_handoff()
    rendered = render_copilable_template(handoff, Path("/tmp/h.json"))
    stream = _utf8_stream()

    written = deliver_prompt(rendered, stream=stream)

    assert "═" in written  # moldura preservada no caminho UTF-8
    assert written == rendered  # entrega íntegra (sem transliteração)


def test_ascii_safe_is_idempotent_and_pure_ascii():
    """_ascii_safe transcreve para ASCII puro e é idempotente."""
    handoff = _make_handoff()
    rendered = render_copilable_template(handoff, Path("/tmp/h.json"))
    once = _ascii_safe(rendered)
    twice = _ascii_safe(once)
    assert once == twice
    once.encode("ascii")  # puro ASCII (não levanta)
    assert "=" in once and "-" in once  # moldura transliterada


# ─────────────────────────────────────────────────────────────────────
# R-04 (SSOT) — deliver_prompt NÃO duplica o texto do template
# ─────────────────────────────────────────────────────────────────────

def test_deliver_prompt_reuses_rendered_text_r04():
    """deliver_prompt opera sobre a STRING dada (saída de render_copilable_template),
    não reconstrói o template — R-04: fonte única do texto preservada.

    Prova: um prompt arbitrário (sem ser do template) é entregue verbatim em UTF-8,
    evidenciando que deliver_prompt não injeta/duplica conteúdo do COPILABLE_TEMPLATE.
    """
    sentinel = "PROMPT ARBITRARIO XYZ — sem moldura"
    stream = _utf8_stream()
    written = deliver_prompt(sentinel, stream=stream)
    assert written == sentinel


def test_template_text_not_duplicated_in_module_source():
    """O texto do template existe UMA única vez no módulo (R-04 — sem 2ª cópia).

    Conta as ocorrências do marcador-âncora do template no fonte do helper: deve
    ser exatamente 1 (a definição de COPILABLE_TEMPLATE). O fix de entrega NÃO
    pode ter introduzido uma segunda cópia textual do bloco.
    """
    import helpers.auto_handoff as mod

    source = Path(mod.__file__).read_text(encoding="utf-8")
    # Âncora única do CORPO do template (a linha-título emoldurada). A frase
    # "PROMPT PARA A PRÓXIMA ETAPA" sozinha aparece também na docstring de
    # render_copilable_template (referência, não cópia) — por isso ancoramos na
    # assinatura literal do template, que só existe na definição de COPILABLE_TEMPLATE.
    anchor = "PROMPT PARA A PRÓXIMA ETAPA — Pipeline A+ (auto-handoff"
    assert source.count(anchor) == 1, (
        f"R-04 violado: corpo do template duplicado ({source.count(anchor)} ocorrências)"
    )
    # E o template é referenciado por nome (COPILABLE_TEMPLATE.format) — nunca
    # reconstruído por concatenação dentro de deliver_prompt/_ascii_safe.
    assert "COPILABLE_TEMPLATE.format(" in source


# ─────────────────────────────────────────────────────────────────────
# Anti-leak (ADR-006) — a saída entregue não contém segredo
# ─────────────────────────────────────────────────────────────────────

def test_deliver_prompt_no_sensitive_leak():
    """A saída entregue não vaza api_key/prompt_content/segredo (ADR-006).

    O prompt copilável só contém metadados/handoff — deliver_prompt apenas o
    roteia, sem anexar nada. Confirma que nenhum marcador sensível aparece.
    """
    handoff = _make_handoff()
    rendered = render_copilable_template(handoff, Path("/tmp/h.json"))
    stream = _cp1252_stream()
    written = deliver_prompt(rendered, stream=stream)
    lowered = written.lower()
    for needle in ("api_key", "apikey", "secret", "password", "bearer ", "sk-"):
        assert needle not in lowered, f"possível leak: {needle!r} na saída entregue"


# ─────────────────────────────────────────────────────────────────────
# E2E — emit(deliver=True) entrega encoding-safe; deliver=False é net-zero
# ─────────────────────────────────────────────────────────────────────

def test_emit_deliver_true_copilable_encoding_safe(tmp_path, monkeypatch):
    """emit(mode=copilable, deliver=True) entrega o prompt em stdout cp1252 sem crash.

    Substitui sys.stdout por um stream cp1252 (simula console Windows) e verifica
    que emit NÃO levanta UnicodeEncodeError e o prompt chega ao stream.
    """
    fake_stdout = _cp1252_stream()
    monkeypatch.setattr(sys, "stdout", fake_stdout)

    handoff = _make_handoff()
    result = emit(
        handoff,
        project_path=tmp_path,
        mode_override="copilable",
        deliver=True,
    )

    assert result.mode == "copilable"
    assert result.prompt is not None  # EmitResult.prompt segue sendo a fonte (R-04)
    raw = fake_stdout.buffer.getvalue()
    assert b"PROMPT PARA A PR" in raw  # entregue (ASCII-safe) ao stdout cp1252
    raw.decode("cp1252")  # bytes válidos cp1252 — prova de não-crash


def test_emit_deliver_false_is_net_zero(tmp_path, monkeypatch):
    """deliver=False (default) NÃO escreve nada no stdout — net-zero/backward-compat."""
    fake_stdout = _cp1252_stream()
    monkeypatch.setattr(sys, "stdout", fake_stdout)

    handoff = _make_handoff()
    result = emit(handoff, project_path=tmp_path, mode_override="copilable")

    assert result.prompt is not None  # prompt ainda disponível no EmitResult
    assert fake_stdout.buffer.getvalue() == b"", (
        "deliver=False deve ser net-zero: nada escrito no stdout"
    )


def test_emit_deliver_true_auto_path_net_zero(tmp_path, monkeypatch):
    """mode=auto com invoke ok: prompt_text=None → deliver=True não escreve nada.

    Garante que o fix do path copilável é NET-ZERO no path auto (passo 2.4):
    em auto puro bem-sucedido não há prompt copilável, logo deliver é no-op.
    """
    from unittest.mock import MagicMock

    from helpers.auto_handoff import HarnessCapabilities

    fake_stdout = _cp1252_stream()
    monkeypatch.setattr(sys, "stdout", fake_stdout)
    caps = HarnessCapabilities(
        supports_spawn=True,
        harness_name="claude-code",
        invoke_subagent=MagicMock(return_value="ok"),
    )
    handoff = _make_handoff()
    result = emit(
        handoff,
        project_path=tmp_path,
        harness_caps=caps,
        mode_override="auto",
        deliver=True,
    )
    assert result.mode == "auto"
    assert result.prompt is None  # auto puro não renderiza copilable
    assert fake_stdout.buffer.getvalue() == b"", "auto path deve ser net-zero"


# ─────────────────────────────────────────────────────────────────────
# ADR-047 — require_user_confirmation acopla a entrega (deliver automático)
# ─────────────────────────────────────────────────────────────────────

def test_require_user_confirmation_auto_delivers_adr047(tmp_path, monkeypatch):
    """ADR-047: numa transição com gate humano (require_user_confirmation=True), a
    entrega liga AUTOMATICAMENTE — SEM deliver=True explícito — porque o próximo
    agente não é spawnado e o operador precisa receber o prompt. Entrega encoding-safe.
    """
    fake_stdout = _cp1252_stream()
    monkeypatch.setattr(sys, "stdout", fake_stdout)

    handoff = _make_handoff()
    result = emit(
        handoff,
        project_path=tmp_path,
        require_user_confirmation=True,  # deliver NÃO é passado — o acoplamento o liga
    )

    assert result.mode == "copilable"
    assert result.prompt is not None
    raw = fake_stdout.buffer.getvalue()
    assert b"PROMPT PARA A PR" in raw, (
        "ADR-047: o gate humano deve entregar o prompt no stdout automaticamente"
    )
    raw.decode("cp1252")  # bytes válidos cp1252 — prova de não-crash
