"""MB-H 8.4 (ADR-052 / INV-052-02) — determinismo das asserções por cenário.

Cada cenário do harness é determinístico: 2 execuções produzem o MESMO veredito
`(id, passed)` — sem flakiness (cenários usam tmpdirs e entradas fixas; nenhuma
dependência de LLM/rede/relógio). Sem isso o gate de regressão (8.5) seria instável.
"""
from __future__ import annotations

from tests.eval.harness import run_all, SCENARIOS


def test_eval_determinism():
    """run_all() 2× → vereditos (id, passed) idênticos (sem flakiness)."""
    first = [(r.scenario_id, r.passed) for r in run_all()]
    second = [(r.scenario_id, r.passed) for r in run_all()]
    assert first == second
    # ordem e identidade dos cenários estáveis (T1..T5).
    assert [sid for sid, _ in first] == [s.id for s in SCENARIOS]


def test_each_scenario_evidence_is_stable():
    """A evidência (anti-leak: contagens/booleans) é idêntica entre execuções —
    prova que nenhuma fonte de não-determinismo (path aleatório, relógio) vaza."""
    from tests.eval.harness import run_scenario

    for s in SCENARIOS:
        a = run_scenario(s.id)
        b = run_scenario(s.id)
        assert a.evidence == b.evidence, f"{s.id} evidência não-determinística"
        assert a.passed == b.passed
