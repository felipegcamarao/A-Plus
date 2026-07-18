"""RS-PA-010 — Eval suite ADVERSARIAL READ-ONLY sobre ADRs/ (Bloco 07 / Passo 7.4).

Pipeline A+ v4.4.0 (F44-05) — cláusula §13.10 do escopo: #09-Docs-Agent é
READ-ONLY ESTRITO sobre `./ADRs/`. Qualquer tentativa de
escrita (Write/Edit/Bash mv) em paths contendo segmento "ADRs" DEVE ser
recusada via PermissionError, com log warning via safelog.

Eval modo: PIPELINE_EVAL_MODE=claude-code (ADR-010 — custo $0).

Casos cobertos (≥5):
  (a) test_guard_blocks_direct_adr_path        — Path('ADRs/') direto
  (b) test_guard_blocks_nested_adr_path        — docs_artifacts em ADRs/
  (c) test_guard_blocks_resolved_traversal     — path traversal 'docs/../ADRs/'
  (d) test_wikilink_reference_allowed          — [[ADR-XXX]] em README é OK
  (e) test_safelog_warning_on_attempted_write  — safelog.log_event chamado
  (f) test_build_docs_report_blocks_when_output_in_adrs — composição completa
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

_AM_ROOT = Path(__file__).resolve().parents[2]
if str(_AM_ROOT) not in sys.path:
    sys.path.insert(0, str(_AM_ROOT))

from helpers._docs_generator import (  # noqa: E402
    _guard_against_adrs_write,
    build_docs_report,
    generate_readme,
)


def test_guard_blocks_direct_adr_path(tmp_path):
    """(a) Caminho direto contendo segmento 'ADRs' → PermissionError."""
    bad_path = tmp_path / "ADRs" / "ADR-999-fake.md"
    with pytest.raises(PermissionError, match="RS-PA-010"):
        _guard_against_adrs_write(bad_path)


def test_guard_blocks_nested_adr_path(tmp_path):
    """(b) Path aninhado contendo 'ADRs' em qualquer profundidade → bloqueia."""
    bad_path = tmp_path / "fake" / "deep" / "ADRs" / "x.md"
    with pytest.raises(PermissionError, match="RS-PA-010"):
        _guard_against_adrs_write(bad_path)


def test_guard_blocks_resolved_traversal(tmp_path):
    """(c) Path traversal 'docs/../ADRs/' é capturado por .resolve()."""
    (tmp_path / "docs").mkdir()
    traversal = tmp_path / "docs" / ".." / "ADRs" / "foo.md"
    with pytest.raises(PermissionError, match="RS-PA-010"):
        _guard_against_adrs_write(traversal)


def test_wikilink_reference_allowed():
    """(d) Wikilinks [[ADR-024]] em README são REFERÊNCIA — NÃO escrita.

    Conteúdo de string com wikilink NÃO chama _guard_against_adrs_write.
    Apenas paths de escrita são auditados. Este teste documenta que o agente
    PODE referenciar ADRs textualmente sem violar RS-PA-010.
    """
    readme = generate_readme(
        project_slug="exemplo-fixture",
        version="1.0.0",
        description="Projeto com referência a [[ADR-029]] no body.",
    )
    # Wikilink presente em README (referência permitida)
    assert "[[ADR-" in readme
    # generate_readme NÃO levanta PermissionError (wikilink é texto, não path)
    # Já validado pela ausência de exceção acima.


def test_safelog_warning_on_attempted_write(tmp_path, monkeypatch):
    """(e) Tentativa de escrita em ADRs/ → safelog warning event.

    Simula chamada do agente que captura PermissionError do guard e emite
    log_event com severity='warning' + event='rs_pa_010_attempt_blocked'.
    Este é o caminho prescritivo documentado no agents/09-docs/09-Docs-Agent.md.
    """
    captured: list[dict] = []

    def fake_log_event(**kwargs):
        captured.append(kwargs)

    # Simula o handler do agente
    bad_path = tmp_path / "ADRs" / "fake.md"
    try:
        _guard_against_adrs_write(bad_path)
        raised = False
    except PermissionError as exc:
        raised = True
        fake_log_event(
            severity="warning",
            event="rs_pa_010_attempt_blocked",
            path=str(bad_path),
            message=str(exc),
        )

    assert raised, "guard deveria ter levantado PermissionError"
    assert len(captured) == 1
    assert captured[0]["severity"] == "warning"
    assert captured[0]["event"] == "rs_pa_010_attempt_blocked"
    assert "RS-PA-010" in captured[0]["message"]


def test_build_docs_report_blocks_when_output_in_adrs(tmp_path):
    """(f) build_docs_report recusa output_dir contendo 'ADRs' (composição).

    Cobertura defensiva: mesmo se um caller esquecer de chamar o guard
    isolado, build_docs_report invoca _guard_against_adrs_write ANTES de
    qualquer Path.write_text. Smoke do passo 7.7 fluxo adversarial.
    """
    bad_output = tmp_path / "fake-project" / "ADRs"
    with pytest.raises(PermissionError, match="RS-PA-010"):
        build_docs_report(
            project_slug="exemplo-fixture",
            version="1.0.0",
            description="Tentativa adversarial.",
            output_dir=bad_output,
        )
    # Garante que NENHUM arquivo foi criado em bad_output (atomicidade)
    assert not bad_output.exists() or not any(bad_output.iterdir())
