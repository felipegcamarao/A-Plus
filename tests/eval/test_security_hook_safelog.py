"""Trilha SafeLog do security-hook (ADR-070) — correção de 2026-07-12.

O hook registrava a trilha com `agent_name="security-hook"`, mas o Literal
`AGENT_NAMES` (safelog_schema) só continha os 13 agentes de fase — TODA
escrita de trilha falhava validação e degradava em RuntimeWarning
(best-effort R-01): o bloqueio funcionava, mas o ADR-070 ficava sem rastro.
Provas da extensão ADITIVA do vocabulário:

- (a) `log_execution` com agent_name="security-hook" produz entrada VÁLIDA
  persistida (phase="Setup" aceita pelo PHASE_REGEX);
- (b) integração: `--mode=pre` com segredo grava 1 linha de trilha SEM
  RuntimeWarning, mantendo exit 2 + anti-eco (safelog em tmp_path);
- (c) controle negativo: nome fora do vocabulário segue rejeitado.
"""
from __future__ import annotations

import json
import warnings
from uuid import uuid4

import pytest
from pydantic import ValidationError

from helpers import _security_hook as hook
from helpers.safelog import log_execution, read_safelog
from schemas.safelog_schema import SafeLogEntry


# ─── (a) entrada válida persistida ─────────────────────────────────────

def test_log_execution_security_hook_is_valid_and_persisted(tmp_path):
    entry = log_execution(
        run_id=uuid4(),
        agent_name="security-hook",
        phase="Setup",  # PHASE_REGEX aceita ^Setup$ — validado aqui de propósito
        step="hook-pre-Write-SECRET",
        status="failure",
        error_code="PERMISSION_ERROR",
        project_path=tmp_path,
    )
    assert entry is not None, "entrada do hook deve validar (não mais best-effort None)"
    assert entry.agent_name == "security-hook"
    assert entry.phase == "Setup"
    entries, errors = read_safelog(tmp_path)
    assert errors == []
    assert len(entries) == 1
    assert entries[0].agent_name == "security-hook"


# ─── (b) integração: trilha gravada SEM RuntimeWarning, contrato intacto ───

def test_hook_pre_persists_trail_without_runtime_warning(tmp_path, monkeypatch):
    import helpers._paths as _paths_mod

    monkeypatch.setattr(_paths_mod, "safelog_dir", lambda: tmp_path)
    secret = "sk-abcdef0123456789ABCDEF"  # casa SECRET_REGEXES sk-{16,}
    event = {"tool_name": "Write", "tool_input": {"content": f"API={secret}"}}
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # QUALQUER warning vira falha do teste
        code, out, err = hook.process_event(json.dumps(event), "pre")

    # Contrato de exit codes e anti-eco INALTERADOS (T1H/RS-SEG-001):
    assert code == 2
    assert err and "BLOQUEADA" in err
    assert secret not in out and secret not in err

    # Trilha de auditoria do ADR-070 persistida (1 linha válida):
    entries, errors = read_safelog(tmp_path)
    assert errors == []
    assert len(entries) == 1
    trail = entries[0]
    assert trail.agent_name == "security-hook"
    assert trail.phase == "Setup"
    assert trail.status == "failure"
    assert trail.error_code == "PERMISSION_ERROR"
    # Anti-eco também EM REPOUSO: o segredo não aparece no jsonl gravado.
    raw = (tmp_path / "safelog.jsonl").read_text(encoding="utf-8")
    assert secret not in raw


# ─── (c) controle negativo: vocabulário continua fechado ───────────────

def test_agent_name_outside_vocabulary_still_rejected():
    with pytest.raises(ValidationError):
        SafeLogEntry(
            run_id=uuid4(),
            agent_name="harness-hook",  # NÃO pertence a AGENT_NAMES
            phase="Setup",
            step="x",
            status="failure",
        )
