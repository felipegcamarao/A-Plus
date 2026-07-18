"""Gate do orquestrador x estado de features (REL-05.1 / MB-1 do ciclo memoria-v610).

Camada 2 da decisão D-03 (defense-in-depth):
  * 1.4 — verificação redundante por DIFF ESTRUTURAL do features-[slug].json
    entre fases (RS-GRD-006): mudança ilegítima (descrição alterada, feature
    adicionada/removida — inclusive por edição DIRETA do JSON, fora do helper)
    bloqueia o avanço com error_code claro; alternância legítima de passes
    (com verificado_por + commit_ref) passa;
  * 1.5 — gate de encerramento da fase 7: passes=true em 100% OU desvio
    documentado com aprovação humana textual (R-03) — 3 cenários.

Tudo em tmp_path com o schema trivial de artefato (mesmo idioma do E2E
test_pipeline_chain_v6) — nenhum teste toca o projeto real.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from helpers import _cycle_gate as cg
from helpers import feature_state as fs
from schemas._base import StrictModel
from schemas.feature_state_schema import FeatureStateSchema


class _TrivialArtifact(StrictModel):
    ok: bool


_STUB_SCHEMAS: dict[str, dict[str, type]] = {
    "execute": {"impl_log": _TrivialArtifact},
    "verify": {"test": _TrivialArtifact, "security": _TrivialArtifact},
    "review": {"staff": _TrivialArtifact, "review": _TrivialArtifact},
    "retrospective": {"retro": _TrivialArtifact},
}


def _valid_artifact(tmp_path: Path, name: str) -> Path:
    p = tmp_path / f"{name}.md"
    p.write_text("---\nok: true\n---\n# artefato\n", encoding="utf-8")
    return p


def _artifacts_for(tmp_path: Path, phase_name: str) -> dict[str, Path]:
    return {n: _valid_artifact(tmp_path, f"{phase_name}-{n}")
            for n in _STUB_SCHEMAS[phase_name]}


def _envelope(passes_all: bool = False) -> dict:
    verificador = "verify" if passes_all else None
    return {
        "slug": "memoria-v610",
        "schema_version": "6.1.0",
        "features": [
            {
                "id": f"CA-{i:02d}",
                "descricao": f"Criterio de aceite numero {i:02d} do ciclo",
                "criterio_verificavel": f"teste verificavel do CA-{i:02d} verde",
                "passes": passes_all,
                "verificado_por": verificador,
                "commit_ref": "abc1234" if passes_all else None,
            }
            for i in (1, 2, 3)
        ],
    }


@pytest.fixture
def gate_env(tmp_path: Path) -> dict:
    """features + baseline coerentes (como após um gate anterior que passou)."""
    feats = tmp_path / "features-memoria-v610.json"
    base = tmp_path / "features-memoria-v610.baseline.json"
    payload = json.dumps(_envelope(), ensure_ascii=False, indent=2) + "\n"
    feats.write_text(payload, encoding="utf-8")
    base.write_text(payload, encoding="utf-8")
    return {"tmp": tmp_path, "features": feats, "baseline": base}


# ─────────────────────────────────────────────────────────────────────────────
# 1.4 — diff estrutural entre fases (RS-GRD-006 / CA-04)
# ─────────────────────────────────────────────────────────────────────────────

def test_gate_bloqueia_descricao_alterada(gate_env):
    """Edição DIRETA do JSON (fora do helper) entre fases → gate bloqueia."""
    raw = json.loads(gate_env["features"].read_text(encoding="utf-8"))
    raw["features"][0]["descricao"] = "Descricao reescrita para caber no codigo"
    gate_env["features"].write_text(json.dumps(raw), encoding="utf-8")
    r = cg.evaluate_phase(
        "execute", _artifacts_for(gate_env["tmp"], "execute"),
        schemas_override=_STUB_SCHEMAS,
        features_path=gate_env["features"],
        features_baseline_path=gate_env["baseline"],
    )
    assert r.outcome == "blocked"
    assert r.subresults["features_guard"] == "blocked"
    assert r.error_code == "VALIDATION_FAIL"
    assert "RS-GRD-006" in r.detail and "descricao" in r.detail


def test_gate_bloqueia_add_remove(gate_env):
    """Feature adicionada OU removida entre fases → gate bloqueia."""
    raw = json.loads(gate_env["features"].read_text(encoding="utf-8"))
    raw["features"].append({
        "id": "CA-99",
        "descricao": "Feature inventada para inflar o verde",
        "criterio_verificavel": "sempre verdadeiro por construcao",
        "passes": True, "verificado_por": "execute", "commit_ref": None,
    })
    gate_env["features"].write_text(json.dumps(raw), encoding="utf-8")
    r = cg.evaluate_phase(
        "verify", _artifacts_for(gate_env["tmp"], "verify"),
        schemas_override=_STUB_SCHEMAS,
        features_path=gate_env["features"],
        features_baseline_path=gate_env["baseline"],
    )
    assert r.outcome == "blocked" and "adicionada: CA-99" in r.detail

    raw2 = json.loads(gate_env["baseline"].read_text(encoding="utf-8"))
    raw2["features"] = raw2["features"][:2]  # remove CA-03
    gate_env["features"].write_text(json.dumps(raw2), encoding="utf-8")
    r2 = cg.evaluate_phase(
        "verify", _artifacts_for(gate_env["tmp"], "verify"),
        schemas_override=_STUB_SCHEMAS,
        features_path=gate_env["features"],
        features_baseline_path=gate_env["baseline"],
    )
    assert r2.outcome == "blocked" and "removida: CA-03" in r2.detail


def test_gate_aceita_toggle_legitimo(gate_env):
    """Alternância legítima via helper (passes + verificado_por + commit_ref)
    entre fases → gate passa e o snapshot pós-pass é atualizável."""
    fs.toggle_passes(
        gate_env["features"], "CA-01", True,
        verificado_por="execute", commit_ref="abc1234",
    )
    r = cg.evaluate_phase(
        "execute", _artifacts_for(gate_env["tmp"], "execute"),
        schemas_override=_STUB_SCHEMAS,
        features_path=gate_env["features"],
        features_baseline_path=gate_env["baseline"],
    )
    assert r.outcome == "passed"
    assert r.subresults["features_guard"] == "passed"
    # snapshot pós-gate (responsabilidade do chamador — main): guardado+atômico
    cg.update_features_baseline(gate_env["features"], gate_env["baseline"])
    novo_base = fs.load(gate_env["baseline"])
    assert novo_base.features[0].passes is True


def test_gate_sem_baseline_passa_e_sem_features_nao_aplica(tmp_path):
    """1ª avaliação (baseline ausente) não bloqueia; projeto sem features file
    (ciclos legados) não ganha subresult — compat retro total."""
    feats = tmp_path / "features-memoria-v610.json"
    feats.write_text(json.dumps(_envelope()), encoding="utf-8")
    r = cg.evaluate_phase(
        "execute", _artifacts_for(tmp_path, "execute"),
        schemas_override=_STUB_SCHEMAS,
        features_path=feats,
        features_baseline_path=tmp_path / "features-memoria-v610.baseline.json",
    )
    assert r.outcome == "passed" and r.subresults["features_guard"] == "passed"

    r2 = cg.evaluate_phase(
        "execute", _artifacts_for(tmp_path, "execute"),
        schemas_override=_STUB_SCHEMAS,
        features_path=tmp_path / "inexistente.json",
        features_baseline_path=None,
    )
    assert r2.outcome == "passed" and "features_guard" not in r2.subresults


def test_gate_features_corrompido_fail_closed(gate_env):
    """features truncado (write parcial simulado) OU baseline ilegível → blocked."""
    gate_env["features"].write_text('{"slug": "memoria-v610", "fea', encoding="utf-8")
    r = cg.evaluate_phase(
        "execute", _artifacts_for(gate_env["tmp"], "execute"),
        schemas_override=_STUB_SCHEMAS,
        features_path=gate_env["features"],
        features_baseline_path=gate_env["baseline"],
    )
    assert r.outcome == "blocked" and r.error_code == "VALIDATION_FAIL"


# ─────────────────────────────────────────────────────────────────────────────
# 1.5 — gate de encerramento (fase 7): passes=100% ou desvio aprovado (CA-05)
# ─────────────────────────────────────────────────────────────────────────────

def _retro_args(tmp_path: Path, feats: Path, base: Path, approval: str) -> dict:
    return dict(
        artifacts=_artifacts_for(tmp_path, "retrospective"),
        schemas_override=_STUB_SCHEMAS,
        human_approval=approval,
        features_path=feats,
        features_baseline_path=base,
    )


def test_gate_fase7_100pct(tmp_path):
    """100% passes=true + GO textual → encerramento passa."""
    feats = tmp_path / "features-memoria-v610.json"
    base = tmp_path / "features-memoria-v610.baseline.json"
    payload = json.dumps(_envelope(passes_all=True), indent=2) + "\n"
    feats.write_text(payload, encoding="utf-8")
    base.write_text(payload, encoding="utf-8")
    kw = _retro_args(tmp_path, feats, base, "GO, encerrar o ciclo")
    r = cg.evaluate_phase("retrospective", kw.pop("artifacts"), **kw)
    assert r.outcome == "passed"
    assert r.subresults["features_complete"] == "passed"


def test_gate_fase7_bloqueia_incompleto(gate_env):
    """Incompleto (0/3) SEM desvio → blocked com error_code claro, mesmo com GO
    genérico (aprovação que não documenta desvio não destrava — R-03)."""
    kw = _retro_args(gate_env["tmp"], gate_env["features"], gate_env["baseline"],
                     "GO, pode encerrar")
    r = cg.evaluate_phase("retrospective", kw.pop("artifacts"), **kw)
    assert r.outcome == "blocked"
    assert r.subresults["features_complete"] == "blocked"
    assert r.error_code == "GATE_NOT_SATISFIED"
    assert "CA-01" in r.detail and "CA-02" in r.detail and "CA-03" in r.detail


def test_gate_fase7_desvio_aprovado(gate_env):
    """Incompleto (2/3) COM desvio documentado citando TODOS os pendentes →
    passa; desvio que NÃO cita todos os pendentes continua bloqueando."""
    fs.toggle_passes(gate_env["features"], "CA-01", True,
                     verificado_por="verify", commit_ref="abc1234")
    fs.toggle_passes(gate_env["features"], "CA-02", True,
                     verificado_por="verify", commit_ref="abc1234")
    # desvio incompleto (não cita CA-03 explicitamente... cita outro id)
    kw = _retro_args(gate_env["tmp"], gate_env["features"], gate_env["baseline"],
                     "GO com desvio aprovado para CA-99")
    r_bad = cg.evaluate_phase("retrospective", kw.pop("artifacts"), **kw)
    assert r_bad.outcome == "blocked"
    # desvio documentado citando o pendente real → destrava (R-03)
    kw2 = _retro_args(gate_env["tmp"], gate_env["features"], gate_env["baseline"],
                      "GO: registro desvio aprovado — CA-03 fica para o proximo ciclo")
    r_ok = cg.evaluate_phase("retrospective", kw2.pop("artifacts"), **kw2)
    assert r_ok.outcome == "passed"
    assert r_ok.subresults["features_complete"] == "passed"


def test_gate_fase7_sem_features_file_nao_aplica(tmp_path):
    """Ciclo legado sem features file: fase 7 segue exigindo só o gate humano."""
    r = cg.evaluate_phase(
        "retrospective", _artifacts_for(tmp_path, "retrospective"),
        schemas_override=_STUB_SCHEMAS, human_approval="GO",
        features_path=tmp_path / "inexistente.json",
        features_baseline_path=None,
    )
    assert r.outcome == "passed" and "features_complete" not in r.subresults


def test_cli_persiste_baseline_pos_pass(tmp_path, monkeypatch):
    """Fio de ponta a ponta do main(): fase 4 passa → baseline gravado; edição
    ilegítima direta em seguida → fase 5 bloqueia com exit 3 (RS-GRD-006)."""
    from datetime import datetime, timezone
    from schemas.cycle_state import CycleState

    monkeypatch.setattr(cg, "PHASE_ARTIFACT_SCHEMAS", _STUB_SCHEMAS)
    now = datetime(2026, 7, 3, 12, 0, 0, tzinfo=timezone.utc).isoformat()
    cg.save_state(tmp_path, CycleState(
        slug="memoria-v610", fase_atual=4, status="running",
        created_at=datetime(2026, 7, 3, tzinfo=timezone.utc),
    ))
    feats, base = cg.features_paths(tmp_path, "memoria-v610")
    feats.write_text(json.dumps(_envelope()), encoding="utf-8")

    impl = _valid_artifact(tmp_path, "impl")
    assert cg.main([
        "--project-dir", str(tmp_path), "--phase", "4",
        "--artifact", f"impl_log={impl}", "--now", now,
    ]) == 0
    assert base.is_file()  # snapshot pós-pass persistido

    raw = json.loads(feats.read_text(encoding="utf-8"))
    raw["features"][0]["criterio_verificavel"] = "criterio afrouxado na calada"
    feats.write_text(json.dumps(raw), encoding="utf-8")
    t = _valid_artifact(tmp_path, "t")
    s = _valid_artifact(tmp_path, "s")
    assert cg.main([
        "--project-dir", str(tmp_path), "--phase", "5",
        "--artifact", f"test={t}", "--artifact", f"security={s}", "--now", now,
    ]) == 3
    assert cg.load_state(tmp_path).status == "blocked"
