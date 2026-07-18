#!/usr/bin/env python3
"""_audit.py — utilitário compartilhado de audit log (RS-015).

Importado por memory_writer.py e memory_reader.py.
SEMPRE abre o arquivo em modo append (mode="a"); nunca em modo write.
Schema validado conforme `00-INDEX.md` ("Schema de audit.md").
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

AUDIT_FIELDS = {"timestamp", "action", "entry_id", "module", "status", "detail"}
# v6.1.0 (REL-05.3): ações de curadoria "delete" e "rehabilitate" — extensão
# ADITIVA do enum (RS-015: 1 linha de audit por operação de curadoria; as ações
# legadas e suas validações permanecem idênticas).
ALLOWED_ACTIONS = {
    "write", "read", "quarantine", "decay", "integrity_check",
    "delete", "rehabilitate",
}
ALLOWED_MODULES = {"memory_writer", "memory_reader", "agent"}
ALLOWED_STATUS = {"ok", "fail"}


def _yaml_quote(value: str) -> str:
    """Quote escape for single-quoted YAML scalar."""
    escaped = value.replace("'", "''")
    return f"'{escaped}'"


def now_iso8601() -> str:
    """UTC ISO8601 with seconds precision."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append_audit(audit_file: Path, entry: dict) -> None:
    """RS-015: anexa 1 entrada ao audit log com schema validado.

    Campos obrigatórios: timestamp, action, entry_id, module, status, detail.
    Action ∈ ALLOWED_ACTIONS, module ∈ ALLOWED_MODULES, status ∈ ALLOWED_STATUS.
    Falta de campo ou valor fora dos enums → ValueError.
    """
    missing = AUDIT_FIELDS - set(entry.keys())
    if missing:
        raise ValueError(f"audit: campos faltando: {sorted(missing)}")
    if entry["action"] not in ALLOWED_ACTIONS:
        raise ValueError(
            f"audit: action invalida: {entry['action']!r} "
            f"(allowed: {sorted(ALLOWED_ACTIONS)})"
        )
    if entry["module"] not in ALLOWED_MODULES:
        raise ValueError(
            f"audit: module invalido: {entry['module']!r} "
            f"(allowed: {sorted(ALLOWED_MODULES)})"
        )
    if entry["status"] not in ALLOWED_STATUS:
        raise ValueError(
            f"audit: status invalido: {entry['status']!r} "
            f"(allowed: {sorted(ALLOWED_STATUS)})"
        )

    audit_file.parent.mkdir(parents=True, exist_ok=True)
    detail = str(entry["detail"])
    block = (
        "\n"
        f"- timestamp: {entry['timestamp']}\n"
        f"  action: {entry['action']}\n"
        f"  entry_id: {entry['entry_id']}\n"
        f"  module: {entry['module']}\n"
        f"  status: {entry['status']}\n"
        f"  detail: {_yaml_quote(detail)}\n"
    )
    with open(audit_file, "a", encoding="utf-8") as fh:
        fh.write(block)


def make_audit_entry(
    action: str,
    entry_id: str,
    module: str,
    status: str,
    detail: str,
) -> dict:
    """Helper: monta dict com timestamp UTC atual."""
    return {
        "timestamp": now_iso8601(),
        "action": action,
        "entry_id": entry_id,
        "module": module,
        "status": status,
        "detail": detail,
    }
