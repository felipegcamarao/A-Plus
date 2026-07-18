"""E2E SEQUENCIAL da cadeia de handoffs (v5.6.0 / REL-03.4 — fecha TS-09).

Antes deste arquivo, cada transição era testada ISOLADA (test_handoff_e2e.py
parametriza 1 par por vez); nenhum teste percorria a cadeia inteira. Aqui a
cadeia real 00→...→12 é executada via `auto_handoff.emit()` reais (sem LLM —
artefatos golden por fase) num workspace_mock isolado (RS-TE-007), validando:

  - artefatos golden preservados após cada transição;
  - handoff JSON gravado no `phase_dir` correto da fase EMISSORA (ADR-040);
  - safelog coerente (1 entrada `auto_handoff_emit` por transição, na ordem);
  - gate quebrado NO MEIO da cadeia falha apontando a fase exata e NÃO grava
    o handoff da transição que falhou (as anteriores permanecem intactas);
  - `emit_terminal` fecha a 13ª etapa sem gravar handoff JSON (contrato #12).

As fases derivam de PHASE_LABELS (SSOT — ADR-067): a suíte NÃO conhece "13".
"""
from __future__ import annotations

from uuid import uuid4

import pytest

from helpers import _paths
from helpers.auto_handoff import (
    GateNotSatisfiedError,
    HarnessCapabilities,
    _canonical_agent_name,
    emit,
    emit_terminal,
)
from helpers.safelog import read_safelog
from tests.factories import make_decision_entry, make_handoff

_SLUG = "fixture-cadeia"


def _fases() -> list[str]:
    """Ordem canônica das fases — derivada da SSOT (config de layout, ADR-075),
    nunca hardcode."""
    import config

    return sorted(config.PHASE_LABELS)


def _caps() -> HarnessCapabilities:
    """Harness determinístico sem spawn → modo copilable sempre."""
    return HarnessCapabilities(
        supports_spawn=False, harness_name="e2e-chain-test", invoke_subagent=None
    )


def _golden(slug: str, fase: str):
    """Grava o artefato golden da fase na SUA subpasta e o retorna."""
    art = _paths.phase_dir(slug, fase) / f"artefato-{fase}.md"
    art.write_text(f"# golden {fase}\n", encoding="utf-8")
    return art


def _emit_transition(
    slug: str, run_id, prev: str, nxt: str, *, gates_passed=(), gates_required=()
):
    art = _golden(slug, prev)
    handoff = make_handoff(
        run_id=run_id,
        previous_agent=prev,
        next_agent=nxt,
        artifact_paths=[art],
        context_summary=f"[{prev} -> {nxt}] transição da cadeia E2E golden",
        decision_log=[make_decision_entry(agent_name=prev)],
        expected_artifacts=[
            (_paths.phase_dir(slug, nxt) / f"artefato-{nxt}.md", "ArtefatoGolden")
        ],
    )
    return emit(
        handoff,
        gates_passed=set(gates_passed),
        gates_required=set(gates_required),
        project_path=_paths.phase_dir(slug, prev),
        harness_caps=_caps(),
    )


def test_chain_00_to_04_e2e(workspace_mock, crossproject_safelog_dir):
    """Cadeia 00→01→02→03→04 de ponta a ponta: handoffs gravados no phase_dir
    da fase emissora, artefatos preservados, safelog na ordem canônica."""
    workspace_mock(cross_project=True, scaffold=_SLUG)
    run_id = uuid4()
    fases = _fases()[:5]

    for prev, nxt in zip(fases, fases[1:]):
        res = _emit_transition(_SLUG, run_id, prev, nxt)
        assert res is not None
        found = list(
            _paths.phase_dir(_SLUG, prev).glob(f"handoff-{prev}-{nxt}-*.json")
        )
        assert len(found) == 1, f"handoff {prev}->{nxt} não gravado no phase_dir emissor"

    # Artefatos golden preservados (emit não move nem apaga).
    for fase in fases[:-1]:
        assert (_paths.phase_dir(_SLUG, fase) / f"artefato-{fase}.md").exists()

    # SafeLog coerente: 1 entrada por transição, na ordem, todas success.
    entries, errors = read_safelog(crossproject_safelog_dir)
    assert errors == []
    emitted = [e for e in entries if e.step == "auto_handoff_emit"]
    assert [e.agent_name for e in emitted] == [
        _canonical_agent_name(p) for p in fases[:-1]
    ]
    assert all(e.status == "success" for e in emitted)


def test_chain_00_to_12_terminal_e2e(workspace_mock, crossproject_safelog_dir):
    """Cadeia COMPLETA (todas as transições da SSOT) + emit_terminal:
    N fases → N-1 handoffs + 1 evento terminal (sem handoff JSON no #12)."""
    workspace_mock(cross_project=True, scaffold=_SLUG)
    run_id = uuid4()
    fases = _fases()

    for prev, nxt in zip(fases, fases[1:]):
        _emit_transition(_SLUG, run_id, prev, nxt)

    final_art = _golden(_SLUG, fases[-1])
    emit_terminal(
        run_id,
        "cadeia E2E golden concluída — ciclo fechado",
        [final_art],
        _paths.phase_dir(_SLUG, fases[-1]),
    )

    # Terminal NÃO grava handoff JSON (contrato exclusivo do #12).
    assert not list(_paths.phase_dir(_SLUG, fases[-1]).glob("handoff-*.json"))

    entries, errors = read_safelog(crossproject_safelog_dir)
    assert errors == []
    emitted = [e for e in entries if e.step == "auto_handoff_emit"]
    assert len(emitted) == len(fases) - 1, "esperada 1 emissão por transição da SSOT"
    terminal = [e for e in entries if e.step == "terminal_event"]
    assert len(terminal) == 1
    assert terminal[0].status == "success"
    assert terminal[0].agent_name == _canonical_agent_name(fases[-1])


def test_chain_gate_quebrado_no_meio_aponta_fase(workspace_mock):
    """Quebrar um gate NO MEIO da cadeia: a transição falha com diagnóstico
    apontando o gate/fase, NÃO grava o handoff da transição quebrada e
    preserva intactas as transições anteriores."""
    workspace_mock(cross_project=True, scaffold=_SLUG)
    run_id = uuid4()
    fases = _fases()[:6]  # 00..05

    for prev, nxt in zip(fases[:4], fases[1:5]):
        _emit_transition(_SLUG, run_id, prev, nxt)

    gate = "G05_test_phase_5_quality_gate"
    with pytest.raises(GateNotSatisfiedError) as exc_info:
        _emit_transition(
            _SLUG, run_id, fases[4], fases[5], gates_required={gate}
        )
    assert gate in str(exc_info.value), "diagnóstico deve citar o gate quebrado"

    # A transição quebrada NÃO deixou handoff (fail-closed, sem side-effect).
    assert not list(_paths.phase_dir(_SLUG, fases[4]).glob("handoff-*.json")), (
        f"gate quebrado em {fases[4]}->{fases[5]} não pode gravar handoff"
    )
    # As 4 transições anteriores permanecem intactas (diagnóstico localiza a fase).
    for prev, nxt in zip(fases[:4], fases[1:5]):
        assert list(
            _paths.phase_dir(_SLUG, prev).glob(f"handoff-{prev}-{nxt}-*.json")
        ), f"transição anterior {prev}->{nxt} foi afetada pelo gate quebrado adiante"
