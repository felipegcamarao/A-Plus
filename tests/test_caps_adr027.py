"""Cap de tamanho ADR-027 fiscalizado pelo lint (MB-D / passo 3.4, RS-SEG-016/AT-11).

Idioma de baseline (como MB-A): o gate falha em arquivo NOVO acima do cap, enquanto
a dívida pré-existente (sub-agentes `01a-e` + orquestrador `01-brainstorm`, sem teste
que os enforçasse) fica documentada em `fixtures/prompt_lint_caps_baseline.json` para
burn-down. Comportamento determinístico provado por fixtures sintéticas.
"""
from __future__ import annotations

import json
from pathlib import Path

from helpers import prompt_lint as pl

CAP_BASELINE = Path(__file__).parent / "fixtures" / "prompt_lint_caps_baseline.json"


def _mk(tmp_path: Path, name: str, size: int) -> Path:
    d = tmp_path / "agents" / name.split("-", 1)[0]
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    p.write_text("x" * size, encoding="utf-8")
    return p


def test_caps_adr027_enforced(tmp_path):
    # sub-agente sintético ACIMA do cap → error; ABAIXO → sem finding
    _mk(tmp_path, "07a-fake.md", pl.SUBAGENT_BYTE_CAP + 100)
    _mk(tmp_path, "07b-ok.md", 1000)
    findings = pl.check_size_caps(tmp_path / "agents")
    by_id = {f.agent_id: f for f in findings}
    assert "07a-fake" in by_id and by_id["07a-fake"].severity == "error"
    assert "07b-ok" not in by_id

    # orquestrador decomposto sintético acima de 200 linhas → error
    d = tmp_path / "agents" / "01-brainstorm"
    d.mkdir(parents=True, exist_ok=True)
    (d / "01-brainstorm-Agent.md").write_text("\n".join(["l"] * 250), encoding="utf-8")
    orch = [f for f in pl.check_size_caps(tmp_path / "agents")
            if f.agent_id == "01-brainstorm" and f.severity == "error"]
    assert orch and orch[0].expected.startswith("<=")


def test_caps_no_new_over_cap_beyond_baseline():
    """Gate R-01: nenhum arquivo NOVO acima do cap além do baseline documentado."""
    baseline = set(json.loads(CAP_BASELINE.read_text(encoding="utf-8"))["over_cap_ids"])
    current = pl.over_cap_ids()
    new_over = current - baseline
    assert not new_over, (
        "arquivo(s) NOVO(s) acima do cap ADR-027 (reduza ou atualize o baseline "
        f"com proveniência): {sorted(new_over)}"
    )


def test_caps_baseline_detects_known_debt():
    """A dívida catalogada (01a-e + orquestrador 01) é de fato detectada (gate não-vácuo)."""
    current = pl.over_cap_ids()
    assert {"01a-captura", "01e-entregavel", "01-brainstorm"} <= current


def test_monolithic_agents_flagged_as_candidates():
    """O maior monolítico remanescente (04-executor) é surfaçado como candidato (warn, não error).

    MB-E (ADR-053): 08-staff foi DECOMPOSTO (orquestrador-fino + 08a..08e) e deixou de ser
    monolítico >50KB → NÃO aparece mais entre os candidatos (regressão da decomposição).
    """
    findings = pl.check_size_caps()
    warn_ids = {f.agent_id for f in findings if f.severity == "warn" and f.kind == pl.KIND_SIZE_CAP}
    assert "04-executor" in warn_ids
    assert "08-staff" not in warn_ids  # decomposto em MB-E — não é mais monólito
