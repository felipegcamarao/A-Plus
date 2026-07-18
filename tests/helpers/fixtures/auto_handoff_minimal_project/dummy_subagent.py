"""Dummy sub-agente para smoke fim-a-fim do helper auto_handoff (Block 06).

Uso (espelha contrato canônico de invocação por Task tool):
    python dummy_subagent.py <handoff_json_path>

Imprime "OK" em stdout quando o handoff JSON é parseável pelo HandoffSchema.
NÃO produz side-effects além do print (read-only — R-01 da fixture).
"""
from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 2:
        print("ERR: handoff JSON path missing", file=sys.stderr)
        return 2
    handoff_path = Path(sys.argv[1])
    if not handoff_path.exists():
        print(f"ERR: handoff JSON not found at {handoff_path}", file=sys.stderr)
        return 3
    # Smoke leve: validar que o arquivo é JSON parseável (não importa schema
    # aqui — fixture serve apenas para provar end-to-end de invocação).
    raw = handoff_path.read_text(encoding="utf-8")
    import json

    try:
        payload = json.loads(raw)
    except Exception as exc:
        print(f"ERR: handoff JSON invalid: {exc}", file=sys.stderr)
        return 4
    if "run_id" not in payload or "previous_agent" not in payload:
        print("ERR: handoff JSON missing required canonical fields", file=sys.stderr)
        return 5
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
