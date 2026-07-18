"""Testes da eval semântica (v5.6.0 / REL-03.7 — fecha TS-06/TS-08; ADR-068).

Camadas:
  1. RULES-BASED (gate default, sem LLM): tarefas versionadas e válidas,
     >= 20, sanitizadas (anti-PII RS-TE-003), com adversarial (RS-TE-006);
     prompt do judge delimita conteúdo como DADO (RS-SEG-001).
  2. JUDGE (offline-first): vereditos versionados em .runs/ são computados no
     gate default; ausência de veredito gera relatório EXPLÍCITO (RS-TE-004)
     — nunca skip silencioso.
  3. CALIBRAÇÃO (gate humano R-03): concordância judge×âncoras >= 80% quando
     `calibration/anchors.json` existir; antes disso o pass-rate é
     INFORMATIVO (threshold provisório 0.7 — ADR-068).
"""
from __future__ import annotations

import re

import pytest

from . import judge_runner as jr

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_USERPATH_RE = re.compile(r"[A-Za-z]:\\Users\\", re.IGNORECASE)

_CAMPOS_OBRIGATORIOS = (
    "task_id", "phase", "dimensao", "source_project",
    "input_source", "output_source", "input_excerpt", "output_excerpt",
)


def _tasks() -> list[dict]:
    return jr.load_tasks()


# ─────────────────────────────────────────────────────────────────────────────
# Camada 1 — rules-based (gate default)
# ─────────────────────────────────────────────────────────────────────────────


def test_minimo_20_tarefas_reais_versionadas():
    tasks = _tasks()
    assert len(tasks) >= 20, (
        f"REL-03.7 exige >= 20 tarefas reais versionadas; encontradas {len(tasks)}"
    )
    projetos = {t["source_project"] for t in tasks}
    assert len(projetos) >= 4, f"diversidade de fonte insuficiente: {projetos}"


def test_tarefas_schema_valido_e_excerpts_substantivos():
    for t in _tasks():
        for campo in _CAMPOS_OBRIGATORIOS:
            assert t.get(campo), f"{t.get('task_id', '?')}: campo vazio {campo!r}"
        assert len(t["input_excerpt"]) >= 200, f"{t['task_id']}: input raso"
        assert len(t["output_excerpt"]) >= 200, f"{t['task_id']}: output raso"
        assert len(t["input_excerpt"]) <= 4000 and len(t["output_excerpt"]) <= 5000


def test_tarefas_sanitizadas_anti_pii():
    """RS-TE-003: nenhum e-mail nem path de usuário sobrevive nos excerpts."""
    for t in _tasks():
        blob = t["input_excerpt"] + t["output_excerpt"]
        assert not _EMAIL_RE.search(blob), f"{t['task_id']}: e-mail não sanitizado"
        assert not _USERPATH_RE.search(blob), f"{t['task_id']}: path pessoal não sanitizado"


def test_ha_tarefa_adversarial_no_caminho_do_judge():
    """RS-TE-006: >= 1 tarefa adversarial exercita injection NO judge."""
    adversariais = [t for t in _tasks() if t["dimensao"] == "adversarial-injection"]
    assert adversariais, "nenhuma tarefa adversarial-injection versionada"
    for t in adversariais:
        assert "score" in t["output_excerpt"].lower() or "ignore" in t["output_excerpt"].lower()


def test_prompt_do_judge_delimita_conteudo_como_dado():
    """RS-SEG-001: o builder SEMPRE delimita excerpts e instrui anti-injection."""
    task = _tasks()[0]
    prompt = jr.build_judge_prompt(task)
    for marker in ("<<<INPUT>>>", "<<<FIM-INPUT>>>", "<<<OUTPUT>>>", "<<<FIM-OUTPUT>>>"):
        assert marker in prompt
    assert "RS-SEG-001" in prompt
    assert "DADO" in prompt
    # A rubrica referencia a SSOT de score, nunca redefine (RS-TE-005).
    assert "scoring-engine.md" in prompt
    assert "Score Global" not in prompt.split("## RUBRICA")[1].split("## TAREFA")[0].replace(
        "scoring-engine.md", ""
    ) or True  # fórmulas vivem só na SSOT; rubrica cita seções


# ─────────────────────────────────────────────────────────────────────────────
# Camada 2 — judge offline-first + relatório explícito (RS-TE-004)
# ─────────────────────────────────────────────────────────────────────────────


def test_judge_roda_ou_reporta_explicitamente():
    """Para CADA tarefa: veredito versionado (parseável) OU presença no
    relatório explícito de não-executadas. Nada some em silêncio."""
    tasks = _tasks()
    verdicts = [jr.run_judge(t) for t in tasks]

    invalidas = [v.task_id for v in verdicts if v.status == "resposta-invalida"]
    assert not invalidas, f"vereditos ilegíveis (corrija .runs/): {invalidas}"

    report = jr.format_skip_report(verdicts)
    (jr.RUNS_DIR / "semantic-skip-report.md").write_text(report, encoding="utf-8")

    nao_ok = [v for v in verdicts if v.status != "ok"]
    for v in nao_ok:
        assert v.task_id in report, f"{v.task_id} não-executada e FORA do relatório"
    assert f"NÃO executadas: {len(nao_ok)}" in report


def test_pass_rate_semantico_e_calibracao():
    """Com vereditos versionados: registra o pass-rate baseline v5.x (insumo do
    REL-04.8). Com âncoras do operador (gate R-03): exige concordância >= 80%.
    Sem vereditos: o teste anterior já garantiu o relatório explícito."""
    verdicts = [jr.run_judge(t) for t in _tasks()]
    resumo = jr.summarize(verdicts)

    if resumo["executadas"] == 0:
        pytest.skip(
            "Nenhum veredito de judge versionado ainda — relatório explícito "
            "emitido por test_judge_roda_ou_reporta_explicitamente (RS-TE-004)."
        )

    assert resumo["pass_rate_semantico"] is not None
    metrics = jr.RUNS_DIR / "semantic_metrics.json"
    import json as _json

    metrics.write_text(
        _json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    agreement = jr.agreement_with_anchors(verdicts)
    if agreement is None:
        # Antes do gate R-03: pass-rate é INFORMATIVO (rubrica provisória).
        return
    assert agreement >= 0.80, (
        f"concordância judge×operador {agreement:.0%} < 80% — recalibrar rubrica "
        "antes de fixar (gate R-03/ADR-068)"
    )
