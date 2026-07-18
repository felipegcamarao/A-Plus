"""REL-04.3 (ADR-073) — E2E do orquestrador determinístico /pipeline (v6).

Dirige a máquina de estados de 7 fases (`schemas.cycle_state`) via os gates
executáveis (`helpers._cycle_gate`), de forma DETERMINÍSTICA (sem LLM/rede;
timestamp injetado). Adapta o E2E do REL-03.4 (`test_pipeline_chain.py`) para
rodar contra o orquestrador em vez de encadear `emit()` manualmente.

Cobre: cadeia feliz 1→7, artefato quebrado bloqueia sem avançar, gate humano
→ awaiting_human → resume, e o fan-in de verify (test ∥ security) com um lado
faltando.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from helpers import _cycle_gate as cg
from schemas._base import StrictModel
from schemas.cycle_state import (
    PHASE_SEQUENCE_V6,
    CycleState,
)

_NOW = datetime(2026, 7, 2, 12, 0, 0, tzinfo=timezone.utc)


# Schema trivial para exercitar a máquina de estados sem construir os 9
# artefatos canônicos (o schema real é exercitado por test_real_schema_integration).
class _TrivialArtifact(StrictModel):
    ok: bool


#: Override: cada fase espera 1 artefato trivial; verify espera 2 (fan-in).
_STUB_SCHEMAS: dict[str, dict[str, type]] = {
    "spec": {"escopo": _TrivialArtifact},
    "threat": {"threat": _TrivialArtifact},
    "plan": {"plan": _TrivialArtifact},
    "execute": {"impl_log": _TrivialArtifact},
    "verify": {"test": _TrivialArtifact, "security": _TrivialArtifact},
    "review": {"staff": _TrivialArtifact, "review": _TrivialArtifact},
    "retrospective": {"retro": _TrivialArtifact},
}


def _valid_artifact(tmp_path: Path, name: str) -> Path:
    p = tmp_path / f"{name}.md"
    p.write_text("---\nok: true\n---\n# artefato\n", encoding="utf-8")
    return p


def _fresh_state(slug: str = "piloto-teste") -> CycleState:
    return CycleState(slug=slug, fase_atual=1, status="running", created_at=_NOW)


def _artifacts_for(tmp_path: Path, phase_name: str) -> dict[str, Path]:
    return {n: _valid_artifact(tmp_path, f"{phase_name}-{n}")
            for n in _STUB_SCHEMAS[phase_name]}


def test_happy_path_full_chain_reaches_done(tmp_path):
    """Cadeia feliz 1→7: cada fase válida avança; gates humanos exigem aprovação;
    fase terminal → status='done'."""
    state = _fresh_state()
    for idx in range(1, len(PHASE_SEQUENCE_V6) + 1):
        phase = PHASE_SEQUENCE_V6[idx - 1]
        assert state.fase_atual == idx
        result = cg.evaluate_phase(
            phase, _artifacts_for(tmp_path, phase),
            human_approval="GO" if phase in {"spec", "plan", "retrospective"} else None,
            schemas_override=_STUB_SCHEMAS,
        )
        assert result.outcome == "passed", f"fase {phase} deveria passar"
        state = cg.advance_state(state, result, now=_NOW)
    assert state.status == "done"
    assert state.results["retrospective"].outcome == "passed"


def test_broken_artifact_blocks_without_advancing(tmp_path):
    """Artefato inválido → outcome blocked, status='blocked', fase não avança."""
    state = _fresh_state()
    # artefato com campo extra → StrictModel(extra=forbid) rejeita
    bad = tmp_path / "escopo-bad.md"
    bad.write_text("---\nok: true\ninvalido: x\n---\n", encoding="utf-8")
    result = cg.evaluate_phase("spec", {"escopo": bad}, human_approval="GO",
                               schemas_override=_STUB_SCHEMAS)
    assert result.outcome == "blocked"
    new = cg.advance_state(state, result, now=_NOW)
    assert new.status == "blocked"
    assert new.fase_atual == 1  # não avançou


def test_human_gate_awaits_then_resumes(tmp_path):
    """Fase spec válida SEM aprovação → awaiting_human (não avança). Com aprovação
    (resume) → avança para threat."""
    state = _fresh_state()
    arts = _artifacts_for(tmp_path, "spec")
    # sem aprovação: gate humano bloqueia (STOP default-deny — ADR-060)
    r_no = cg.evaluate_phase("spec", arts, human_approval=None, schemas_override=_STUB_SCHEMAS)
    assert r_no.outcome == "blocked" and r_no.error_code == "GATE_NOT_SATISFIED"
    s_wait = cg.advance_state(state, r_no, now=_NOW)
    assert s_wait.status == "blocked" and s_wait.fase_atual == 1
    # resume com GO textual → passa e avança
    r_go = cg.evaluate_phase("spec", arts, human_approval="GO, aprovado",
                             schemas_override=_STUB_SCHEMAS)
    assert r_go.outcome == "passed" and r_go.human_approval == "GO, aprovado"
    s_next = cg.advance_state(state, r_go, now=_NOW)
    assert s_next.status == "running" and s_next.fase_atual == 2


def test_verify_fan_in_requires_both_subresults(tmp_path):
    """Fase verify com só um dos dois artefatos (test ∥ security) → blocked."""
    only_test = {"test": _valid_artifact(tmp_path, "verify-test")}
    r = cg.evaluate_phase("verify", only_test, schemas_override=_STUB_SCHEMAS)
    assert r.outcome == "blocked"
    assert r.subresults.get("test") == "passed"
    assert r.subresults.get("security") == "blocked"
    # com ambos → passa
    both = {
        "test": _valid_artifact(tmp_path, "vt"),
        "security": _valid_artifact(tmp_path, "vs"),
    }
    r2 = cg.evaluate_phase("verify", both, schemas_override=_STUB_SCHEMAS)
    assert r2.outcome == "passed"


def test_cli_happy_and_blocked(tmp_path, monkeypatch):
    """CLI end-to-end: persiste estado, retorna exit 0 (passou) e exit 3 (bloqueado).
    Usa o schema trivial (monkeypatch) para exercitar o fluxo CLI sem construir os
    9 artefatos canônicos — a integração com o schema real é coberta à parte."""
    monkeypatch.setattr(cg, "PHASE_ARTIFACT_SCHEMAS", _STUB_SCHEMAS)
    # estado inicial em disco
    cg.save_state(tmp_path, _fresh_state())
    esc = _valid_artifact(tmp_path, "escopo")
    code = cg.main([
        "--project-dir", str(tmp_path), "--phase", "1",
        "--artifact", f"escopo={esc}", "--approval", "GO", "--now", _NOW.isoformat(),
    ])
    assert code == 0
    reloaded = cg.load_state(tmp_path)
    assert reloaded.fase_atual == 2 and reloaded.status == "running"

    # fase 2 sem artefato → bloqueia (exit 3), não avança
    code2 = cg.main([
        "--project-dir", str(tmp_path), "--phase", "2", "--now", _NOW.isoformat(),
    ])
    assert code2 == 3
    assert cg.load_state(tmp_path).status == "blocked"


def test_real_schema_integration_rejects_garbage(tmp_path):
    """Integração com o schema REAL: um artefato lixo na fase spec (EscopoSchema)
    é bloqueado por validate_artifact (prova que a tabela canônica está ligada)."""
    garbage = tmp_path / "escopo-lixo.md"
    garbage.write_text("isto não é um escopo válido", encoding="utf-8")
    r = cg.evaluate_phase("spec", {"escopo": garbage}, human_approval="GO")
    assert r.outcome == "blocked"  # EscopoSchema real rejeita


def test_phase_sequence_has_seven_phases():
    assert len(PHASE_SEQUENCE_V6) == 7
    assert PHASE_SEQUENCE_V6[0] == "spec" and PHASE_SEQUENCE_V6[-1] == "retrospective"
