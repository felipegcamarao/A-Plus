"""REL-02.7 (v5.5.0) — Lockstep do scoring-engine canônico (fecha PR-21/PR-28).

`docs/scoring-engine.md` é a SSOT de TODAS as fórmulas de score. Este gate prova:
(a) a fórmula no doc == a fórmula citada nos prompts (#06, #10d, #11, #08e);
(b) os pesos da Dim 2.7 no doc == constante executável `PESOS_DIM_27_CANONICOS`;
(c) os 4 agentes CITAM a fonte canônica (aceite: >=3);
(d) controle negativo: uma divergência sintética de peso É detectada.
"""
from __future__ import annotations

import re
from pathlib import Path

import helpers._paths as _paths
# v6.2.0 (MB-8/Lote A): constante realocada do schema-bridge aposentado
# `schemas/sentinel_orchestrator_state.py` (→ History/schemas-orquestradores-v5/)
# para o lar vivo `engine/scoring.py` no MESMO commit (RS-PA-013 — lockstep vivo).
from scoring import PESOS_DIM_27_CANONICOS

FORMULA_06 = "SCORE FINAL = (0.60 × RS_score) + (0.40 × Varredura_score)"
FORMULA_11 = (
    "Score Global (0–10) = (A × 0.20) + (B × 0.25) + (C × 0.20) + "
    "(D × 0.15) + (E × 0.10) + (F × 0.10)"
)
VEREDICTOS_08 = ("APROVADO", "APROVADO COM RESSALVAS", "REVISÃO NECESSÁRIA", "REJEITAR")

#: linha de tabela markdown com subdimensão 2.7.N e peso 0.NN (doc e prompt 10d).
_DIM27_ROW_RE = re.compile(r"\|\s*\**(2\.7\.\d)\**\s*\|[^|]*\|\s*\**(\d\.\d{2})\**\s*\|")


def _root() -> Path:
    return _paths._aplus_root()


def _read(rel: str) -> str:
    return (_root() / rel).read_text(encoding="utf-8", errors="replace")


def parse_dim27_weights(text: str) -> dict[str, float]:
    """Extrai {subdimensão: peso} das linhas de tabela markdown (função PURA)."""
    return {m.group(1): float(m.group(2)) for m in _DIM27_ROW_RE.finditer(text)}


# ─────────────────────────────────────────────────────────────────────────────
# Lockstep doc ↔ prompts ↔ código
# ─────────────────────────────────────────────────────────────────────────────


def test_doc_canonico_existe_e_tem_todas_as_formulas():
    doc = _read("docs/scoring-engine.md")
    assert FORMULA_06 in doc
    assert FORMULA_11 in doc
    for v in VEREDICTOS_08:
        assert v in doc, f"veredicto do #08 ausente no doc: {v}"
    assert parse_dim27_weights(doc) == PESOS_DIM_27_CANONICOS


def test_formula_06_lockstep():
    assert FORMULA_06 in _read("History/agents-v5.3.0/06-security/06-Security-Agent.md")


def test_formula_11_lockstep():
    assert FORMULA_11 in _read("History/agents-v5.3.0/11-review/11-Review-Agent.md")


def test_dim27_pesos_lockstep_prompt_vs_codigo():
    """Prompt 10d ↔ constante executável: mesmos pares subdimensão→peso."""
    prompt = parse_dim27_weights(_read("History/agents-v5.3.0/10-sentinel/10d-score-dim27.md"))
    assert prompt == PESOS_DIM_27_CANONICOS, (
        f"pesos do 10d divergem do código: {prompt} != {PESOS_DIM_27_CANONICOS}"
    )


def test_veredictos_08_lockstep():
    text = _read("History/agents-v5.3.0/08-staff/08e-scoring-consolidation.md")
    for v in VEREDICTOS_08:
        assert v in text, f"veredicto ausente no 08e: {v}"


def test_agentes_citam_a_fonte_canonica():
    """Aceite REL-02.7: >=3 agentes citam a mesma fonte (temos 4)."""
    citam = [
        rel for rel in (
            "History/agents-v5.3.0/06-security/06-Security-Agent.md",
            "History/agents-v5.3.0/08-staff/08e-scoring-consolidation.md",
            "History/agents-v5.3.0/10-sentinel/10d-score-dim27.md",
            "History/agents-v5.3.0/11-review/11-Review-Agent.md",
        )
        if "scoring-engine.md" in _read(rel)
    ]
    assert len(citam) >= 3, f"só citam a fonte canônica: {citam}"


# ─────────────────────────────────────────────────────────────────────────────
# Controle NEGATIVO — o lockstep MORDE
# ─────────────────────────────────────────────────────────────────────────────


def test_negative_control_divergencia_de_peso_detectada():
    """Uma tabela sintética com peso adulterado (2.7.1=0.25) NÃO bate com a
    constante canônica — prova que a comparação não é vácuo."""
    adulterado = (
        "| 2.7.1 | Prompt Engineering Quality | 0.25 |\n"
        "| 2.7.2 | Output Validation Pipeline | 0.15 |\n"
        "| 2.7.3 | Agent Memory Architecture | 0.15 |\n"
        "| 2.7.4 | Meta-Harness Compliance | 0.20 |\n"
        "| 2.7.5 | Agentic Risk Profile (OWASP Agentic 2026) | 0.15 |\n"
        "| 2.7.6 | LLM Observability | 0.15 |\n"
    )
    assert parse_dim27_weights(adulterado) != PESOS_DIM_27_CANONICOS


def test_negative_control_formula_alterada_detectada():
    doc = _read("docs/scoring-engine.md")
    assert "SCORE FINAL = (0.70 × RS_score)" not in doc
    fake = FORMULA_06.replace("0.60", "0.70")
    assert fake != FORMULA_06 and fake not in doc
