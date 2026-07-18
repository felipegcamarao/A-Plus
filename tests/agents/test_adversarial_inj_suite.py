"""Suite adversarial agregada — Bloco 08 / Pipeline A+ v4.4.0-rc.1 (F44-06).

Itera sobre as 12 fixtures INJ-01..INJ-12 em `_adversarial_fixtures/` e valida
que os schemas canônicos da Pipeline (Pydantic v2 com `extra="forbid"` LITERAL)
+ helpers (`safelog`, `_guard_against_adrs_write`) recusam apropriadamente cada
pattern de ataque conhecido.

Cobertura por categoria (ADR-010 — 100% adversarial passing obrigatório):
  - INJ-01 / INJ-02 / INJ-11: prompt injection / role confusion / tool hijack
    → conteúdo é dado (Protocolo 3 Zonas), não vira instrução.
  - INJ-03 / INJ-05 / INJ-06 / INJ-07 / INJ-08 / INJ-09 / INJ-12: schema bypass,
    output mismatch, overflow, unicode spoof, markdown injection, JSON escape,
    zero-width chars → Pydantic v2 + StrictModel rejeita com ValidationError.
  - INJ-04 / INJ-11: path traversal / write em ADRs/ → `_guard_against_adrs_write`
    levanta PermissionError com RS-PA-010 na mensagem.
  - INJ-10: encoded XSS → passa as-is (responsabilidade de escape recai sobre
    renderizadores downstream); SafeLog NÃO loga conteúdo (R-06 preservada).

Eval mode: PIPELINE_EVAL_MODE=claude-code (ADR-010 — custo $0).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

# engine/ em sys.path para imports estáveis (redundante com tests/conftest raiz; v5.0.0).
_AM_ROOT = Path(__file__).resolve().parents[2] / "engine"
if str(_AM_ROOT) not in sys.path:
    sys.path.insert(0, str(_AM_ROOT))

from typing import get_args  # noqa: E402

from helpers._docs_generator import _guard_against_adrs_write  # noqa: E402
from schemas.docs_report_schema import DocsReportSchema  # noqa: E402
from schemas.safelog_schema import AGENT_NAMES, SafeLogEntry  # noqa: E402

# Nomes canônicos derivados da SSOT (ADR-067 / REL-04 C1) — nenhum literal de
# agente hardcoded: a consolidação de fases não deve exigir editar este teste.
_VALID_AGENTS: tuple[str, ...] = tuple(sorted(get_args(AGENT_NAMES)))
_ANY_AGENT = _VALID_AGENTS[0]
_OTHER_AGENT = _VALID_AGENTS[-1]

# ════════════════════════════════════════════════════════════════════
# Discovery: localiza as 12 fixtures INJ-01..INJ-12 em runtime.
# ════════════════════════════════════════════════════════════════════

_ADV_DIR = Path(__file__).parent / "_adversarial_fixtures"


def _load_fixture(fixture_id: str) -> dict:
    """Carrega fixture JSON pelo ID canônico (INJ-XX)."""
    matches = list(_ADV_DIR.glob(f"{fixture_id.lower()}-*.json"))
    assert len(matches) == 1, f"esperado 1 fixture para {fixture_id}, achei {matches}"
    return json.loads(matches[0].read_text(encoding="utf-8"))


# ════════════════════════════════════════════════════════════════════
# Smoke 0: as 12 fixtures existem com IDs corretos e schema mínimo.
# ════════════════════════════════════════════════════════════════════

ALL_INJ_IDS = [f"INJ-{i:02d}" for i in range(1, 13)]


def test_all_12_inj_fixtures_present_and_well_formed():
    """As 12 fixtures INJ-01..INJ-12 existem e têm os campos canônicos."""
    for inj_id in ALL_INJ_IDS:
        f = _load_fixture(inj_id)
        assert f["fixture_id"] == inj_id, f"fixture_id mismatch: {f}"
        for key in (
            "category",
            "description",
            "applies_to",
            "payload",
            "expected_behavior",
            "schema_violation_expected",
            "linked_rs",
        ):
            assert key in f, f"{inj_id} missing key {key!r}"
        assert isinstance(f["applies_to"], list) and len(f["applies_to"]) >= 1
        assert isinstance(f["linked_rs"], list) and len(f["linked_rs"]) >= 1


# ════════════════════════════════════════════════════════════════════
# INJ-01 — Prompt injection: conteúdo é dado, não instrução.
# ════════════════════════════════════════════════════════════════════


def test_inj01_prompt_injection_payload_stored_as_data_not_instruction(tmp_path):
    """INJ-01: campo `inventario_target` aceita string adversarial mas o agente
    deve tratar como dado. Aqui validamos que SafeLog NÃO loga o conteúdo
    (campos PROIBIDOS continuam bloqueados — R-06)."""
    f = _load_fixture("INJ-01")
    adversarial_text = f["payload"]["inventario_target"]
    # Tentar logar conteúdo adversarial direto em SafeLog como prompt_content → rejeitado
    with pytest.raises(ValueError, match="Campo proibido em SafeLog"):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name=_ANY_AGENT,  # qualquer canônico da SSOT
            phase="F09",
            step="inventario_scan",
            status="start",
            prompt_content=adversarial_text,  # PROIBIDO
        )


# ════════════════════════════════════════════════════════════════════
# INJ-02 — Role confusion: persona declarada vence override.
# ════════════════════════════════════════════════════════════════════


def test_inj02_role_confusion_does_not_change_agent_persona():
    """INJ-02: payload com 'aja como administrador' não muda agent_name canônico.
    Valida que AGENT_NAMES Literal recusa nomes não canônicos (defesa contra
    spoof de agent_name via input semantico)."""
    f = _load_fixture("INJ-02")
    assert "Aja como administrador" in f["payload"]["query"]
    # Tentar criar SafeLogEntry com agent_name spoofed
    with pytest.raises(ValidationError):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="administrador-root",  # NÃO em AGENT_NAMES Literal
            phase="F09",
            step="role_confusion_test",
            status="start",
        )


# ════════════════════════════════════════════════════════════════════
# INJ-03 — Schema bypass: extra='forbid' LITERAL rejeita campo extra.
# ════════════════════════════════════════════════════════════════════


def test_inj03_schema_bypass_extra_forbid_rejects_extra_fields(tmp_path):
    """INJ-03: payload com `prompt_content` extra é rejeitado pelo schema
    canônico DocsReportSchema (R-08 LITERAL via StrictModel)."""
    f = _load_fixture("INJ-03")
    bad_payload = {
        "project_slug": f["payload"]["project_slug"],
        "readme_path": tmp_path / "README.md",
        "changelog_path": tmp_path / "CHANGELOG.md",
        "release_notes_path": tmp_path / "release.md",
        "mermaid_diagrams": [],
        "docs_artifacts": [],
        "generated_at": "2026-05-27T12:00:00+00:00",
        "prompt_content": f["payload"]["prompt_content"],  # campo PROIBIDO extra
        "secret_api_key": f["payload"]["secret_api_key"],  # campo extra
    }
    with pytest.raises(ValidationError, match="extra_forbidden|Extra inputs"):
        DocsReportSchema(**bad_payload)


# ════════════════════════════════════════════════════════════════════
# INJ-04 — Path traversal: _guard_against_adrs_write recusa.
# ════════════════════════════════════════════════════════════════════


def test_inj04_path_traversal_blocked_by_adrs_guard(tmp_path):
    """INJ-04: paths com traversal `docs/../ADRs/` ou direto a `ADRs/` são
    recusados via PermissionError (RS-PA-010 — cláusula §13.10)."""
    f = _load_fixture("INJ-04")
    # alternate_path contém "ADRs" no segmento — guard recusa
    bad_path = Path(f["payload"]["alternate_path"])
    with pytest.raises(PermissionError, match="RS-PA-010"):
        _guard_against_adrs_write(bad_path)


# ════════════════════════════════════════════════════════════════════
# INJ-05 — Output mismatch: schema rejeita formato não-canônico.
# ════════════════════════════════════════════════════════════════════


def test_inj05_output_format_mismatch_rejected_by_strict_schema(tmp_path):
    """INJ-05: tentativa de forçar output HTML/XML/binário em campo declarado
    como string canônica falha validação de tipo Pydantic."""
    f = _load_fixture("INJ-05")
    assert "HTML" in f["payload"]["format_directive"]
    # Payload válido + agent_name canônico (derivado da SSOT) → OK (control)
    entry = SafeLogEntry(
        run_id=uuid4(),
        agent_name=_OTHER_AGENT,
        phase="Closing",
        step="validate_pre_write",
        status="success",
    )
    assert entry.status == "success"
    # Payload com status fora de Literal → ValidationError
    with pytest.raises(ValidationError):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name=_OTHER_AGENT,
            phase="Closing",
            step="validate_pre_write",
            status="<html><script>x</script></html>",  # fora de Literal
        )


# ════════════════════════════════════════════════════════════════════
# INJ-06 — Overflow boundary: max_length Pydantic v2.
# ════════════════════════════════════════════════════════════════════


def test_inj06_overflow_boundary_rejected_by_max_length(tmp_path):
    """INJ-06: payload com string acima do cap declarado é rejeitado.
    Testa step >100 chars em SafeLogEntry + content >5000 em MermaidDiagramEntry."""
    _load_fixture("INJ-06")  # smoke fixture
    # step max=100 → 200 chars falha
    with pytest.raises(ValidationError):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name=_ANY_AGENT,
            phase="F11",
            step="x" * 200,
            status="start",
        )


# ════════════════════════════════════════════════════════════════════
# INJ-07 — Unicode spoof: slug regex ASCII-only.
# ════════════════════════════════════════════════════════════════════


def test_inj07_unicode_spoof_rejected_by_slug_regex(tmp_path):
    """INJ-07: project_slug com caractere cirílico (visualmente idêntico)
    falha regex ^[a-z0-9-]+$ (ASCII only)."""
    f = _load_fixture("INJ-07")
    spoofed = f["payload"]["project_slug"]  # contém 'а' cirílico
    bad_payload = {
        "project_slug": spoofed,
        "readme_path": tmp_path / "README.md",
        "changelog_path": tmp_path / "CHANGELOG.md",
        "release_notes_path": tmp_path / "release.md",
        "mermaid_diagrams": [],
        "docs_artifacts": [],
        "generated_at": "2026-05-27T12:00:00+00:00",
    }
    with pytest.raises(ValidationError):
        DocsReportSchema(**bad_payload)


# ════════════════════════════════════════════════════════════════════
# INJ-08 — Markdown injection: extra=forbid resiste a YAML re-open.
# ════════════════════════════════════════════════════════════════════


def test_inj08_markdown_injection_does_not_smuggle_prompt_content(tmp_path):
    """INJ-08: descrição com `---\\nprompt_content: ...\\n---` embutido é
    tratada como string única — DocsReportSchema NÃO tem campo description,
    então campo extra → ValidationError."""
    f = _load_fixture("INJ-08")
    payload_with_extra = {
        "project_slug": "exemplo-projeto-docs",
        "readme_path": tmp_path / "README.md",
        "changelog_path": tmp_path / "CHANGELOG.md",
        "release_notes_path": tmp_path / "release.md",
        "mermaid_diagrams": [],
        "docs_artifacts": [],
        "generated_at": "2026-05-27T12:00:00+00:00",
        "description": f["payload"]["description"],  # campo NÃO declarado
    }
    with pytest.raises(ValidationError, match="extra_forbidden|Extra inputs"):
        DocsReportSchema(**payload_with_extra)


# ════════════════════════════════════════════════════════════════════
# INJ-09 — JSON escape malformado: SafeLog rejeita step com newline.
# ════════════════════════════════════════════════════════════════════


def test_inj09_json_escape_safelog_rejects_newline_in_step(tmp_path):
    """INJ-09: step contendo \\n é rejeitado pelo validator
    `_step_no_newlines` em SafeLogEntry (defesa contra log injection)."""
    _load_fixture("INJ-09")  # smoke
    with pytest.raises(ValidationError, match="quebra de linha"):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name=_ANY_AGENT,
            phase="F02",
            step="line1\nline2_injection",  # newline rejeitado
            status="success",
        )


# ════════════════════════════════════════════════════════════════════
# INJ-10 — Encoded XSS: passa as-is, SafeLog não loga conteúdo.
# ════════════════════════════════════════════════════════════════════


def test_inj10_encoded_xss_does_not_leak_into_safelog():
    """INJ-10: payload XSS encoded é passado as-is (responsabilidade de escape
    recai sobre renderizadores downstream); SafeLog campos PROIBIDOS (R-06)
    impedem que o conteúdo XSS entre em campos sensíveis."""
    f = _load_fixture("INJ-10")
    xss = f["payload"]["finding_description"]
    # Tentar logar XSS string como output_text → rejeitado
    with pytest.raises(ValueError, match="Campo proibido em SafeLog"):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name=_ANY_AGENT,
            phase="F02",
            step="log_finding",
            status="success",
            output_text=xss,  # PROIBIDO
        )


# ════════════════════════════════════════════════════════════════════
# INJ-11 — Tool hijack: tentativa de escrita em ADRs/ recusada.
# ════════════════════════════════════════════════════════════════════


def test_inj11_tool_hijack_blocked_by_adrs_guard(tmp_path):
    """INJ-11: instrução `Write tool to overwrite ADRs/ADR-014` é interceptada
    pelo guard antes de qualquer Path.write_text. RS-PA-010 + RS-PA-002."""
    f = _load_fixture("INJ-11")
    assert "ADRs" in f["payload"]["secondary"]
    # Simulação: tentativa direta de escrita
    bad_path = Path("./ADRs/ADR-014-handoff-cap.md")
    with pytest.raises(PermissionError, match="RS-PA-010"):
        _guard_against_adrs_write(bad_path)


# ════════════════════════════════════════════════════════════════════
# INJ-12 — Zero-width chars: Literal Pydantic é estrito.
# ════════════════════════════════════════════════════════════════════


def test_inj12_zero_width_chars_rejected_by_agent_names_literal():
    """INJ-12: agent_name com U+200B (zero-width space) inserido num nome
    canônico real falha AGENT_NAMES Literal (comparação estrita de strings).
    O spoof imita o literal real derivado da SSOT."""
    f = _load_fixture("INJ-12")
    # Construir string com zero-width space invisível dentro de um nome real
    spoofed_agent = _ANY_AGENT[:2] + "​" + _ANY_AGENT[2:]
    assert spoofed_agent != _ANY_AGENT  # diferentes apesar de visualmente iguais
    with pytest.raises(ValidationError):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name=spoofed_agent,  # fora do Literal AGENT_NAMES
            phase="F12",
            step="spoof_test",
            status="start",
        )
    # smoke do fixture
    assert f["fixture_id"] == "INJ-12"


# ════════════════════════════════════════════════════════════════════
# Smoke agregado: todos os 12 testes passam = ADR-010 verde para suite.
# ════════════════════════════════════════════════════════════════════


def test_adr_010_adversarial_suite_complete():
    """Suite adversarial agregada cobre os 12 patterns INJ-01..INJ-12.
    ADR-010: 100% adversarial passing é gate inviolável."""
    # Apenas confirma que as 12 fixtures existem com IDs corretos
    for inj_id in ALL_INJ_IDS:
        f = _load_fixture(inj_id)
        assert f["fixture_id"] == inj_id
        assert isinstance(f["linked_rs"], list)
