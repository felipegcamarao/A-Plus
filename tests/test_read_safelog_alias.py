"""MB-G 7.2 (ADR-054 / INV-054-02/03) — alias read-time de nomes históricos.

A renumeração linear ADR-035 (v5.0.0) trocou os NÚMEROS da cauda preservando a
IDENTIDADE de cada agente. Entradas de `safelog.jsonl` gravadas ANTES da
renumeração carregam os literais antigos (`08-retrospective`, `07-staff`, …) que
não pertencem mais a `AGENT_NAMES`. `read_safelog` agora os normaliza na LEITURA,
ANTES de validar, SEM jamais reescrever o JSONL append-only — entradas legadas
voltam a aparecer na agregação (mesmo idioma do alias de error_code/ADR-051).
"""
from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

import pytest

from helpers.safelog import read_safelog, aggregate_run
from schemas.safelog_schema import AGENT_NAMES, _LEGACY_AGENT_NAME_ALIASES


def _legacy_line(agent_name: str, *, step: str = "F08") -> str:
    return json.dumps({
        "run_id": str(uuid4()),
        "agent_name": agent_name,
        "phase": "Closing",
        "step": step,
        "status": "success",
        "tokens_in": 10, "tokens_out": 20, "latency_ms": 120,
        "artifact_paths": [],
        "error_code": None,
        "timestamp": "2026-04-01T00:00:00+00:00",
        "cost_usd": 0.001,
    })


def test_legacy_agent_name_normalized_on_read(tmp_path):
    """Uma entrada legada `08-retrospective` (exemplo do sub-plano) é normalizada
    na leitura para o canônico `12-retrospective`."""
    target = tmp_path / "safelog.jsonl"
    raw_before = _legacy_line("08-retrospective") + "\n"
    target.write_text(raw_before, encoding="utf-8")

    entries, errors = read_safelog(tmp_path)
    assert errors == [], f"alias deveria salvar a leitura, mas houve erros: {errors}"
    assert len(entries) == 1
    assert entries[0].agent_name == "12-retrospective"

    # Append-only intocado: o disco ainda contém o literal legado bruto.
    assert target.read_text(encoding="utf-8") == raw_before
    assert "08-retrospective" in target.read_text(encoding="utf-8")


def test_all_six_legacy_names_recovered_in_aggregation(tmp_path):
    """Os 6 nomes pré-ADR-035 voltam a aparecer na agregação (antes seriam linhas
    corruptas descartadas, sumindo do `aggregate_run`)."""
    target = tmp_path / "safelog.jsonl"
    lines = [_legacy_line(old) for old in _LEGACY_AGENT_NAME_ALIASES]
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")

    entries, errors = read_safelog(tmp_path)
    assert errors == []
    assert len(entries) == len(_LEGACY_AGENT_NAME_ALIASES) == 6
    agg = aggregate_run(entries)
    # cada nome canônico-alvo aparece na latência por agente
    by_agent = agg["latency_total_ms_by_agent"]
    for canonical in _LEGACY_AGENT_NAME_ALIASES.values():
        assert canonical in by_agent


def test_canonical_names_pass_through_unchanged(tmp_path):
    """Nomes JÁ canônicos (faixa estável + cauda nova) NÃO são tocados pelo alias."""
    target = tmp_path / "safelog.jsonl"
    target.write_text(
        _legacy_line("04-executor") + "\n" + _legacy_line("12-retrospective") + "\n",
        encoding="utf-8",
    )
    entries, errors = read_safelog(tmp_path)
    assert errors == []
    names = {e.agent_name for e in entries}
    assert names == {"04-executor", "12-retrospective"}


def test_alias_map_targets_are_canonical_and_keys_are_not(tmp_path):
    """INV-054-03: todo VALOR ∈ AGENT_NAMES; nenhuma CHAVE legada colide com um
    nome canônico atual (senão o alias mascararia um nome válido)."""
    canonical = set(AGENT_NAMES.__args__)
    for old, new in _LEGACY_AGENT_NAME_ALIASES.items():
        assert new in canonical, f"alias {old!r}→{new!r} aponta p/ nome não-canônico"
        assert old not in canonical, f"chave legada {old!r} colide com nome canônico atual"
    # mapa cobre exatamente a cauda renumerada (6 identidades).
    assert len(_LEGACY_AGENT_NAME_ALIASES) == 6


def test_legacy_name_and_legacy_errorcode_compose(tmp_path):
    """Os dois aliases (nome + error_code) compõem na mesma linha sem interferência."""
    target = tmp_path / "safelog.jsonl"
    obj = json.loads(_legacy_line("09-sentinel", step="block"))
    obj["status"] = "failure"
    obj["error_code"] = "pipeline_blocked"  # legado free-form (ADR-051)
    target.write_text(json.dumps(obj) + "\n", encoding="utf-8")

    entries, errors = read_safelog(tmp_path)
    assert errors == []
    assert len(entries) == 1
    assert entries[0].agent_name == "10-sentinel"          # alias de nome (ADR-054)
    assert entries[0].error_code == "BLOCKED_NEXT_PHASE"   # alias de código (ADR-051)
