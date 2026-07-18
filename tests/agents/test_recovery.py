"""Recovery de falha no MEIO do ciclo (v5.6.0 / REL-03.5 — fecha TS-10).

Antes deste arquivo, nenhum teste provava o comportamento do pipeline quando um
agente morre no meio, um rate-limit bloqueia a transição ou um artefato chega
corrompido na fase seguinte — o risco era estado inconsistente SILENCIOSO.
Os 3 cenários provam: estado consistente + sinalização explícita + NENHUM
avanço silencioso. Tudo em workspace_mock/tmp_path (RS-TE-007).
"""
from __future__ import annotations

from uuid import uuid4

import pytest

from helpers import _paths
from helpers._integrity import record_integrity, verify_integrity
from helpers._validate_handoff import validate_artifact
from helpers.auto_handoff import BlockedNextPhaseError, HarnessCapabilities, emit
from helpers.safelog import log_execution, read_safelog
from schemas.context_schema import ContextSchema
from tests.factories import make_handoff

_SLUG = "fixture-recovery"


def _caps() -> HarnessCapabilities:
    return HarnessCapabilities(
        supports_spawn=False, harness_name="recovery-test", invoke_subagent=None
    )


def test_recovery_agente_interrompido_estado_parcial_sinalizado(
    workspace_mock, crossproject_safelog_dir
):
    """(a) Agente interrompido no meio: o artefato PARCIAL gravado é rejeitado
    pelo pre-flight da fase seguinte (VALIDATION detecta frontmatter truncado),
    o safelog carrega o ErrorCode canônico da interrupção e NENHUM handoff
    existe — o estado é consistente e a falha é auditável, não silenciosa."""
    workspace_mock(cross_project=True, scaffold=_SLUG)
    run_id = uuid4()

    # O agente "morre" no meio da escrita: frontmatter truncado.
    partial = _paths.phase_dir(_SLUG, "00-brief") / f"context-{_SLUG}.md"
    partial.write_text('---\nnome_projeto: "Truncad', encoding="utf-8")

    # Trilha da interrupção (o harness registra a falha com código canônico).
    log_execution(
        run_id=run_id, agent_name="00-brief", phase="F00",
        step="interrompido_no_meio", status="failure", error_code="TIMEOUT",
        project_path=crossproject_safelog_dir,
    )

    # Fase seguinte NÃO avança: o pre-flight rejeita o artefato parcial.
    result = validate_artifact(partial, ContextSchema)
    assert not result.ok, "artefato parcial passou pelo pre-flight — avanço silencioso!"

    # Estado consistente: nenhum handoff foi emitido para a fase interrompida.
    assert not list(_paths.phase_dir(_SLUG, "00-brief").glob("handoff-*.json"))

    # Sinalização: a interrupção está no safelog com o ErrorCode correto.
    entries, errors = read_safelog(crossproject_safelog_dir)
    assert errors == []
    interrupted = [e for e in entries if e.step == "interrompido_no_meio"]
    assert len(interrupted) == 1
    assert interrupted[0].status == "failure"
    assert interrupted[0].error_code == "TIMEOUT"


def test_recovery_ratelimit_handoff_blocked_nao_avanca(
    workspace_mock, crossproject_safelog_dir
):
    """(b) Rate-limit/timeout upstream: handoff com block_next_phase=True
    levanta BlockedNextPhaseError, NÃO grava handoff JSON (fail-closed) e
    deixa trilha de auditoria BLOCKED_NEXT_PHASE no safelog (ADR-051)."""
    workspace_mock(cross_project=True, scaffold=_SLUG)

    handoff = make_handoff(
        previous_agent="04-executor",
        next_agent="05-test",
        block_next_phase=True,
        block_reason="rate-limit upstream — aguardando cooldown do provedor",
    )
    with pytest.raises(BlockedNextPhaseError, match="rate-limit"):
        emit(
            handoff,
            project_path=_paths.phase_dir(_SLUG, "04-executor"),
            harness_caps=_caps(),
        )

    # NÃO avança: nenhum handoff JSON gravado.
    assert not list(_paths.phase_dir(_SLUG, "04-executor").glob("handoff-*.json"))

    # Sinalização: evento de bloqueio auditado com código canônico.
    entries, errors = read_safelog(crossproject_safelog_dir)
    assert errors == []
    blocked = [e for e in entries if e.step == "auto_handoff_blocked"]
    assert len(blocked) == 1
    assert blocked[0].status == "failure"
    assert blocked[0].error_code == "BLOCKED_NEXT_PHASE"


def test_recovery_artefato_corrompido_detectado_na_fase_seguinte(workspace_mock):
    """(c) Artefato corrompido entre fases: a fase N grava o artefato + hash
    (_integrity); corrupção posterior é DETECTADA pelo verify_integrity da
    fase N+1 (hash mismatch), com diagnóstico apontando o arquivo exato."""
    ws = workspace_mock(cross_project=True, scaffold=_SLUG)

    # Fase N: grava artefato e registra o hash de integridade.
    art_dir = _paths.phase_dir(_SLUG, "03-plan")
    artefato = art_dir / f"plano-implementacao-{_SLUG}.md"
    artefato.write_text("# plano golden — conteudo integro\n", encoding="utf-8")
    integrity_md = art_dir / "integrity.md"
    record_integrity([artefato], integrity_md)

    # Sanidade: íntegro logo após o registro.
    ok = verify_integrity(integrity_md, art_dir)
    assert ok["ok"] is True and ok["checked"] == 1

    # Corrupção no meio do caminho (disco/editor/merge malfeito).
    artefato.write_text("# plano ADULTERADO\n", encoding="utf-8")

    # Fase N+1 detecta: hash mismatch com o arquivo exato no diagnóstico.
    res = verify_integrity(integrity_md, art_dir)
    assert res["ok"] is False, "corrupção passou despercebida — avanço silencioso!"
    assert len(res["mismatches"]) == 1
    assert res["mismatches"][0]["file"] == artefato.name
    assert res["mismatches"][0]["reason"] == "hash mismatch"

    # Arquivo AUSENTE (deleção acidental) também é sinalizado, não ignorado.
    artefato.unlink()
    res2 = verify_integrity(integrity_md, art_dir)
    assert res2["ok"] is False
    assert res2["mismatches"][0]["reason"] == "arquivo ausente"
