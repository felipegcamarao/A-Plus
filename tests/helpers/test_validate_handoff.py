"""Testes do `helpers/_validate_handoff.py` (ADR-011 — Sentinel v1.1.0).

Cobre o contrato `validate_artifact(path, schema) → HandoffValidationResult`:
happy paths (markdown frontmatter, JSON, YAML puro), failures (missing field,
parse error, file not found, quarantine), e anti-leak (RS-017).

Schemas usados:
- `_TestSchema` (inline, StrictModel) para testar mecânica do helper
  isolada da semântica dos schemas canônicos.
- `MemoryEntrySchema` (canônico) para validar 1 caminho de schema real.

Escolha de fixtures via `tmp_path` (não arquivos versionados): cada teste
escreve o input mínimo necessário, mantendo a suíte autocontida.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import pytest

from _validate_handoff import (
    HandoffValidationResult,
    _detect_and_parse,
    _ensure_no_forbidden,
    _FORBIDDEN_FIELDS,
    validate_artifact,
)
from helpers.auto_handoff import ErrorCode
from schemas._base import StrictModel
from schemas.memory_entry_schema import MemoryEntrySchema


# --------- Schema de teste inline ---------

class _TestSchema(StrictModel):
    """Schema minimalista para isolar a mecânica do helper."""

    nome: str
    versao: int
    tipo: Literal["a", "b"]


# --------- Helpers de fixture ---------

def _write(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def _sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


# =================================================================
# 1. Happy path — Markdown com YAML frontmatter
# =================================================================

def test_happy_path_markdown_frontmatter(tmp_path: Path):
    artifact = tmp_path / "valid.md"
    _write(
        artifact,
        "---\n"
        "nome: exemplo\n"
        "versao: 1\n"
        "tipo: a\n"
        "---\n"
        "Corpo do markdown — ignorado pelo helper.\n",
    )
    result = validate_artifact(artifact, _TestSchema)
    assert isinstance(result, HandoffValidationResult)
    assert result.ok is True
    assert result.errors == []
    assert result.warnings == []
    assert result.schema_name == "_TestSchema"
    assert result.artifact_path == str(artifact.resolve())


# =================================================================
# 2. Happy path — JSON puro
# =================================================================

def test_happy_path_json_pure(tmp_path: Path):
    """Schema canônico MemoryEntrySchema para input JSON puro."""
    artifact = tmp_path / "memory.json"
    content = (
        '{"id": "abc1234567890def", "type": "pattern",'
        ' "content": "' + ("padrao consolidado para validacao do helper " * 3) + '",'
        ' "relevance_score": 0.8, "quarantine": false,'
        ' "context_tags": ["test", "v110"],'
        ' "source_project": "sentinel-agent",'
        ' "created_at": "2026-04-27T12:00:00Z",'
        ' "hash_content": "' + _sha256("ok") + '"}'
    )
    _write(artifact, content)
    result = validate_artifact(artifact, MemoryEntrySchema)
    assert result.ok is True, result.errors
    assert result.errors == []
    assert result.schema_name == "MemoryEntrySchema"


# =================================================================
# 3. Happy path — YAML puro (sem frontmatter)
# =================================================================

def test_happy_path_yaml_pure_emits_warning(tmp_path: Path):
    artifact = tmp_path / "valid.yaml"
    _write(
        artifact,
        "nome: exemplo\nversao: 2\ntipo: b\n",
    )
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is True
    assert any("yaml-puro" in w for w in result.warnings), result.warnings


# =================================================================
# 4. Schema mismatch — campo obrigatório ausente
# =================================================================

def test_schema_mismatch_missing_required_field(tmp_path: Path):
    artifact = tmp_path / "incomplete.md"
    _write(
        artifact,
        "---\n"
        "nome: exemplo\n"
        "versao: 1\n"
        "---\n",
    )
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is False
    assert any(e.startswith("[missing]") for e in result.errors), result.errors
    assert all("tipo" in e or "[missing]" in e for e in result.errors)


# =================================================================
# 5. Parse error — frontmatter YAML quebrado
# =================================================================

def test_parse_error_broken_frontmatter(tmp_path: Path):
    artifact = tmp_path / "broken.md"
    _write(
        artifact,
        "---\n"
        "nome: \"unbalanced\n"
        "versao: 1\n"
        "tipo: a\n"
        "---\n",
    )
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is False
    assert any(e.startswith("[parse_error]") for e in result.errors), result.errors


# =================================================================
# 6. File not found
# =================================================================

def test_file_not_found(tmp_path: Path):
    artifact = tmp_path / "nope.md"
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is False
    assert len(result.errors) == 1
    assert result.errors[0].startswith("[file_not_found]")
    assert result.warnings == []


# =================================================================
# 7. Quarantine flag — RS-014
# =================================================================

def test_quarantine_flag_blocks_validation(tmp_path: Path):
    artifact = tmp_path / "quarantined.md"
    _write(
        artifact,
        "---\n"
        "nome: exemplo\n"
        "versao: 1\n"
        "tipo: a\n"
        "quarantine: true\n"
        "---\n",
    )
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is False
    assert len(result.errors) == 1
    assert result.errors[0].startswith("[quarantined]")
    assert any("quarentena" in w for w in result.warnings), result.warnings


# =================================================================
# 8. Anti-leak — RS-017: result não contém termo proibido
# =================================================================

def test_ensure_no_forbidden_does_not_raise_on_clean_result(tmp_path: Path):
    artifact = tmp_path / "valid.md"
    _write(
        artifact,
        "---\nnome: exemplo\nversao: 1\ntipo: a\n---\n",
    )
    result = validate_artifact(artifact, _TestSchema)
    _ensure_no_forbidden(result)
    assert result.ok is True


def test_ensure_no_forbidden_raises_when_forbidden_term_in_string_field():
    poisoned = HandoffValidationResult(
        ok=True,
        artifact_path="/tmp/api_key/leak.md",
        schema_name="_TestSchema",
        errors=[],
        warnings=[],
    )
    with pytest.raises(RuntimeError, match="termo proibido"):
        _ensure_no_forbidden(poisoned)


# =================================================================
# 9. Frontmatter não-dict (lista YAML)
# =================================================================

def test_frontmatter_not_dict_raises_parse_error(tmp_path: Path):
    artifact = tmp_path / "list_frontmatter.md"
    _write(
        artifact,
        "---\n"
        "- just\n"
        "- a list\n"
        "---\nbody\n",
    )
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is False
    assert any(e.startswith("[parse_error]") for e in result.errors), result.errors


# =================================================================
# 10. RS-013 — body com `eval(...)` literal NÃO é executado
# =================================================================

def test_rs013_body_with_eval_literal_is_not_executed(tmp_path: Path):
    """Confirma que parser ignora body Markdown e nunca executa código."""
    artifact = tmp_path / "with_eval.md"
    body_with_eval = (
        "---\n"
        "nome: exemplo\n"
        "versao: 1\n"
        "tipo: a\n"
        "---\n"
        "Texto descritivo. eval('os.system(\"echo HACKED\")') — literal benigno.\n"
    )
    _write(artifact, body_with_eval)
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is True
    # Nenhuma string contendo "HACKED" no result (sanity defesa em profundidade)
    for s in [*result.errors, *result.warnings]:
        assert "HACKED" not in s


# =================================================================
# 11. Result invariants — ok ⇔ len(errors) == 0
# =================================================================

@pytest.mark.parametrize(
    "case_name,builder",
    [
        ("file_not_found", lambda p: p / "missing.md"),
    ],
)
def test_invariant_ok_iff_no_errors_failure(tmp_path: Path, case_name, builder):
    artifact = builder(tmp_path)
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok == (len(result.errors) == 0)


def test_invariant_ok_iff_no_errors_success(tmp_path: Path):
    artifact = _write(
        tmp_path / "ok.md",
        "---\nnome: exemplo\nversao: 1\ntipo: a\n---\n",
    )
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is True
    assert result.ok == (len(result.errors) == 0)
    assert result.schema_name == _TestSchema.__name__


# =================================================================
# 12. _detect_and_parse — heurística direta (cobre branch JSON puro do helper)
# =================================================================

def test_detect_and_parse_json_pure():
    parsed, warning = _detect_and_parse('{"a": 1, "b": "x"}')
    assert parsed == {"a": 1, "b": "x"}
    assert warning is None


def test_detect_and_parse_yaml_pure_returns_warning():
    parsed, warning = _detect_and_parse("k: v\nn: 7\n")
    assert parsed == {"k": "v", "n": 7}
    assert warning is not None
    assert "yaml-puro" in warning


def test_detect_and_parse_yaml_pure_not_dict_raises():
    with pytest.raises(ValueError, match="não é dict"):
        _detect_and_parse("- a\n- b\n")


# =================================================================
# 13. IO error — path existe mas read_text falha (cobre branch [io_error])
# =================================================================

def test_io_error_when_path_is_directory(tmp_path: Path):
    """Diretório passa o exists() mas falha em read_text (PermissionError no Windows)."""
    artifact = tmp_path / "actually-a-dir"
    artifact.mkdir()
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is False
    assert len(result.errors) == 1
    assert result.errors[0].startswith("[io_error]")


# =================================================================
# 14. Forbidden fields constant é íntegro
# =================================================================

def test_forbidden_fields_set_contains_canonical_terms():
    expected_min = {"api_key", "password", "secret", "token"}
    assert expected_min <= _FORBIDDEN_FIELDS


# =================================================================
# 15. F10 (MB-10/10.3) — error_code canônico no resultado de validação
# =================================================================

def test_validation_failure_sets_validation_fail_code(tmp_path: Path):
    """Falha de validação de schema → result.error_code == VALIDATION_FAIL (F10)."""
    artifact = _write(
        tmp_path / "incomplete.md",
        "---\nnome: exemplo\nversao: 1\n---\n",  # falta 'tipo' (obrigatório)
    )
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is False
    assert result.error_code == ErrorCode.VALIDATION_FAIL


def test_success_has_no_error_code(tmp_path: Path):
    """Sucesso → result.error_code is None (sem diagnóstico de erro)."""
    artifact = _write(
        tmp_path / "ok.md",
        "---\nnome: exemplo\nversao: 1\ntipo: a\n---\n",
    )
    result = validate_artifact(artifact, _TestSchema)
    assert result.ok is True
    assert result.error_code is None


def test_any_gate_failure_sets_validation_fail_code(tmp_path: Path):
    """Invariante: qualquer falha do gate (ex.: file_not_found) → VALIDATION_FAIL."""
    result = validate_artifact(tmp_path / "nope.md", _TestSchema)
    assert result.ok is False
    assert result.error_code == ErrorCode.VALIDATION_FAIL
    # error_code é rótulo fixo (str-enum), nunca carrega dado de runtime (anti-leak).
    assert result.error_code == "VALIDATION_FAIL"
