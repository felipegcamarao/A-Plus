"""
Testes do `ImplementationLogSchema` — Passo 2.4 do Block 2 (v3.1.0).
"""
from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from schemas._md_loader import (
    load_md_with_frontmatter,
    save_md_with_frontmatter,
    validate_md_against_schema,
)
from schemas.implementation_log_schema import (
    ImplementationLogSchema,
    StepLogEntry,
)

FIXTURES = Path(__file__).parent / "fixtures"


def test_load_valid_implementation_log():
    log = validate_md_against_schema(
        FIXTURES / "implementation-log-sample.md", ImplementationLogSchema
    )
    assert log.slug == "sample-impl-log"
    assert log.bloco_atual == 1
    assert log.status_geral == "em_andamento"
    assert "1" in log.blocos
    assert log.blocos["1"][0].status == "concluido"


def test_step_log_status_enum():
    for st in ("pendente", "em_andamento", "concluido", "bloqueado", "skip"):
        StepLogEntry(passo_id="1.1", status=st)
    with pytest.raises(ValidationError):
        StepLogEntry(passo_id="1.1", status="finalizado")


def test_step_log_passo_id_format():
    StepLogEntry(passo_id="1.1", status="pendente")
    with pytest.raises(ValidationError, match="passo_id"):
        StepLogEntry(passo_id="1", status="pendente")


def test_step_log_hash_arquivos_validated():
    valid_hash = "0123456789abcdef" * 4
    s = StepLogEntry(
        passo_id="1.1", status="concluido",
        hash_arquivos={"x.py": valid_hash},
    )
    assert s.hash_arquivos["x.py"] == valid_hash
    with pytest.raises(ValidationError, match="hash inválido"):
        StepLogEntry(
            passo_id="1.1", status="concluido",
            hash_arquivos={"x.py": "not-a-sha"},
        )


def test_implementation_log_run_id_invalid(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "implementation-log-sample.md")
    fm["run_id"] = "not-uuid"
    target = tmp_path / "log-bad.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, ImplementationLogSchema)


def test_implementation_log_block_key_invalid(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "implementation-log-sample.md")
    fm["blocos"]["bloco_um"] = []
    target = tmp_path / "log-bad-block.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, ImplementationLogSchema)


def test_implementation_log_block_key_16_accepted(tmp_path: Path):
    # DESC-02/MB-08: cap das chaves de bloco ampliado 8→16 (alinhado com
    # bloco_atual le=16 / ADR-023). Logar blocos "9".."16" (MB-09+) agora valida.
    fm, body = load_md_with_frontmatter(FIXTURES / "implementation-log-sample.md")
    fm["blocos"]["16"] = [{"passo_id": "16.1", "status": "pendente"}]
    target = tmp_path / "log-block-16.md"
    save_md_with_frontmatter(target, fm, body)
    log = validate_md_against_schema(target, ImplementationLogSchema)
    assert "16" in log.blocos


def test_implementation_log_block_key_17_rejected(tmp_path: Path):
    # Boundary: chave 17 está fora do range 1-16.
    fm, body = load_md_with_frontmatter(FIXTURES / "implementation-log-sample.md")
    fm["blocos"]["17"] = [{"passo_id": "17.1", "status": "pendente"}]
    target = tmp_path / "log-block-17.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError, match="1-16"):
        validate_md_against_schema(target, ImplementationLogSchema)


def test_implementation_log_status_geral_enum(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "implementation-log-sample.md")
    fm["status_geral"] = "completo"
    target = tmp_path / "log-bad-status.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, ImplementationLogSchema)


def test_implementation_log_extra_field_rejected(tmp_path: Path):
    fm, body = load_md_with_frontmatter(FIXTURES / "implementation-log-sample.md")
    fm["rogue"] = "x"
    target = tmp_path / "log-rogue.md"
    save_md_with_frontmatter(target, fm, body)
    with pytest.raises(ValidationError):
        validate_md_against_schema(target, ImplementationLogSchema)
