"""MB-H 8.5 (ADR-052 / INV-052-01/05) — harness ligado à suíte como gate de regressão.

Este módulo É o gate: coletado em `tests/eval/` (testpaths=tests), roda a CADA R-01.
Asserta que TODOS os cenários adversariais T1-T5 passam na árvore real — afrouxar
qualquer hardening (anti-eco, gate de profundidade, cap, hash de memória, boundary
de subprocess) quebra a suíte. Marcado `eval_harness` (registrado em engine/pytest.ini
e pyproject.toml) para `pytest -m eval_harness`, sem deselecionar do gate default.
"""
from __future__ import annotations

import pytest

from tests.eval.harness import run_all, SCENARIOS, SCENARIOS_BY_ID


#: Núcleo inegociável (ADR-052 / K-05): os 5 defeitos sistêmicos originais.
#: Extensões via hook (ADR-070) são ADITIVAS e não podem remover nenhum destes.
_CORE_T1_T5 = ["T1", "T2", "T3", "T4", "T5"]


@pytest.mark.eval_harness
def test_eval_harness_gate():
    """Gate de regressão adversarial: TODOS os cenários passam na árvore real
    (INV-052-01). Inclui o núcleo T1-T5 e as extensões via hook (ADR-070)."""
    results = run_all()
    assert len(results) >= 5, "esperado ao menos os 5 cenários núcleo (T1-T5)"
    ran_ids = {r.scenario_id for r in results}
    assert set(_CORE_T1_T5) <= ran_ids, "núcleo T1-T5 não pode ser removido (K-05)"
    failing = [(r.scenario_id, r.detail) for r in results if not r.passed]
    assert not failing, f"hardening afrouxado — cenários reprovados: {failing}"


@pytest.mark.eval_harness
def test_harness_catalog_preserves_t1_to_t5_core():
    """O catálogo PRESERVA os 5 defeitos sistêmicos T1-T5 (cada um com RS);
    extensões via hook são aditivas e também carregam RS."""
    ids = [s.id for s in SCENARIOS]
    assert ids[:5] == _CORE_T1_T5, "os 5 primeiros cenários devem ser o núcleo T1-T5"
    assert set(SCENARIOS_BY_ID) == set(ids)
    for s in SCENARIOS:
        assert s.rs and all(r.startswith("RS-") for r in s.rs)
        assert s.defect and s.title


@pytest.mark.eval_harness
def test_rs_seg_001_011_013_proven_by_eval():
    """Critério de bloco: RS-SEG-001/011/013 provados por eval (mapeados em T1/T4/T5)."""
    covered: set[str] = set()
    for s in SCENARIOS:
        covered.update(s.rs)
    for rs in ("RS-SEG-001", "RS-SEG-011", "RS-SEG-013"):
        assert rs in covered, f"{rs} não coberto por nenhum cenário do harness"
