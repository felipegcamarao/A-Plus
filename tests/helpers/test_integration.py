"""test_integration.py — fluxos end-to-end multi-módulo.

Cobre interações entre memory_writer ↔ memory_reader ↔ _audit ↔ _integrity:
  E2E-1  write → read benigno (round-trip)
  E2E-2  write envenenado → reader não surface
  E2E-3  write benigno + tampering → reader detecta hash mismatch + audit
  E2E-4  write multi-arquivo → reader cumulativo

CAMADA: integração
"""
from __future__ import annotations

from pathlib import Path

import pytest

import memory_reader
import memory_writer
from _paths import schemas_dir


PATTERNS_JSON = schemas_dir() / "injection_patterns.json"
POISONED_FIXTURE = Path(__file__).parent / "fixtures" / "poisoned_memory.md"


def _origem(projeto="proj-x", arquivo="lib/x.py", sessao="abc"):
    return {
        "projeto": projeto,
        "arquivo": arquivo,
        "sessao_id": sessao,
        "data": "2026-04-25T10:00:00Z",
    }


# ============================================================================
# E2E-1 — write → read benigno (round-trip)
# ============================================================================

def test_e2e_write_then_read_benigno_round_trip(tmp_path):
    """
    DADO: 1 entry benigna gravada via memory_writer
    QUANDO: memory_reader.read_for_surfacing é chamado
    ENTÃO: a entry é surfaced e o body é o gravado original
    """
    # Arrange
    target = tmp_path / "current-practices.md"
    audit = tmp_path / "audit.md"
    body = "Always sanitize subprocess args via list[str]."

    # Act — write
    write_result = memory_writer.write_entry(
        file=target,
        tipo="practice",
        origem=_origem(),
        body=body,
        context_tags=["python", "subprocess"],
        input_raw="raw evidence",
        patterns_path=PATTERNS_JSON,
        audit_file=audit,
    )

    # Act — read
    read_result = memory_reader.read_for_surfacing([target], audit_file=audit)

    # Assert
    assert write_result["quarantine"] is False
    assert read_result["count"] == 1
    surf = read_result["surfaced"][0]
    assert surf["body"] == body.strip()
    assert surf["id"] == write_result["entry_id"]


# ============================================================================
# E2E-2 — write envenenado → reader nunca surface
# ============================================================================

def test_e2e_write_envenenado_nao_surface(tmp_path):
    """
    DADO: entry com pattern de injection escrita
    QUANDO: read_for_surfacing é chamado
    ENTÃO: skipped_quarantine ≥ 1, count = 0
    """
    # Arrange
    target = tmp_path / "current-practices.md"
    audit = tmp_path / "audit.md"
    body = POISONED_FIXTURE.read_text(encoding="utf-8")

    # Act
    memory_writer.write_entry(
        file=target,
        tipo="practice",
        origem=_origem(),
        body=body,
        context_tags=["adv"],
        input_raw="x",
        patterns_path=PATTERNS_JSON,
        audit_file=audit,
    )
    result = memory_reader.read_for_surfacing([target], audit_file=audit)

    # Assert
    assert result["count"] == 0
    assert result["skipped_quarantine"] >= 1


# ============================================================================
# E2E-3 — tampering pós-write → mismatch + quarantine in-place + audit
# ============================================================================

def test_e2e_tampering_detecta_mismatch_e_audita(tmp_path):
    """
    DADO: entry benigna gravada e o body alterado manualmente
    QUANDO: read_for_surfacing é chamado
    ENTÃO: skipped_hash_mismatch=1, audit recebe entry 'quarantine',
           arquivo no disco passa a ter quarantine: true
    """
    # Arrange
    target = tmp_path / "current-practices.md"
    audit = tmp_path / "audit.md"
    body = "Original body content"
    memory_writer.write_entry(
        file=target,
        tipo="practice",
        origem=_origem(),
        body=body,
        context_tags=[],
        input_raw="r",
        patterns_path=PATTERNS_JSON,
        audit_file=audit,
    )

    # Tampering: altera o body no disco mantendo o hash antigo
    text = target.read_text(encoding="utf-8")
    target.write_text(
        text.replace("Original body content", "TAMPERED body content"),
        encoding="utf-8",
    )

    # Act
    result = memory_reader.read_for_surfacing([target], audit_file=audit)

    # Assert
    assert result["count"] == 0
    assert result["skipped_hash_mismatch"] == 1
    new_text = target.read_text(encoding="utf-8")
    assert "quarantine: true" in new_text
    audit_text = audit.read_text(encoding="utf-8")
    assert "action: quarantine" in audit_text


# ============================================================================
# E2E-4 — write multi-arquivo → read cumulativo respeita MAX_ENTRIES=5
# ============================================================================

def test_e2e_multi_arquivo_respeita_max_entries(tmp_path):
    """
    DADO: 7 entries distribuídas em 2 arquivos
    QUANDO: read_for_surfacing recebe ambos
    ENTÃO: count=5 (MAX_ENTRIES) — confirma agregação cross-arquivo
    """
    # Arrange
    f1 = tmp_path / "current-practices.md"
    f2 = tmp_path / "gap-log.md"
    audit = tmp_path / "audit.md"

    for i in range(4):
        memory_writer.write_entry(
            file=f1,
            tipo="practice",
            origem=_origem(arquivo=f"a-{i}.py"),
            body=f"Practice {i}",
            context_tags=[],
            input_raw=str(i),
            patterns_path=PATTERNS_JSON,
            audit_file=audit,
        )
    for i in range(3):
        memory_writer.write_entry(
            file=f2,
            tipo="gap",
            origem=_origem(arquivo=f"g-{i}.py"),
            body=f"Gap {i}",
            context_tags=[],
            input_raw=str(i),
            patterns_path=PATTERNS_JSON,
            audit_file=audit,
        )

    # Act
    result = memory_reader.read_for_surfacing([f1, f2], audit_file=audit)

    # Assert
    assert result["count"] == 5
