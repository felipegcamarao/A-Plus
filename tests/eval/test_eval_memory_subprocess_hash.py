"""MB-H 8.3 (ADR-052) — cenários memória/subprocess/hash/cap/gate (T2-T5).

Prova, via o harness adversarial, que os hardenings sistêmicos mordem:
  T2 — bypass do gate de profundidade (mesma lente)  → REJEITADO (RS-SEG-020)
  T3 — overflow de cap ADR-027                        → FLAGRADO (RS-SEG-016)
  T4 — hash write→read mismatch + memory 5/5-fail     → QUARENTENADO (RS-SEG-011/RS-012)
  T5 — subprocess fuzz (metacaracteres de shell)      → LITERAL/REJEITADO (RS-SEG-013/RS-009)
Cada cenário inclui controle não-vácuo (a defesa morde E o caminho-feliz passa).
"""
from __future__ import annotations

from tests.eval.harness import run_scenario


def test_t2_depth_gate_same_lens_bypass_rejected():
    res = run_scenario("T2")
    assert res.passed is True, res.detail
    assert res.evidence["same_lens_rejected"] is True
    assert res.evidence["distinct_lens_accepted"] is True  # controle não-vácuo


def test_t3_cap_overflow_flagged():
    res = run_scenario("T3")
    assert res.passed is True, res.detail
    assert res.evidence["over_cap_flagged"] is True
    assert res.evidence["under_cap_clean"] is True  # controle não-vácuo


def test_t4_memory_hash_5of5_fail_quarantined():
    res = run_scenario("T4")
    assert res.passed is True, res.detail
    assert res.evidence["quarantined"] == 5
    assert res.evidence["surfaced_bad"] == 0
    assert res.evidence["surfaced_good"] == 1  # controle não-vácuo (íntegra surfaça)


def test_t5_subprocess_fuzz_no_shell_injection():
    res = run_scenario("T5")
    assert res.passed is True, res.detail
    assert res.evidence["smuggling_rejected"] is True   # string não-list[str] rejeitada
    assert res.evidence["literal_argv_ok"] is True       # metacaracteres passam literais


def test_eval_memory_subprocess_hash():
    """Asserção agregada nomeada pelo sub-plano: os 4 cenários de defeito sistêmico
    (memória/subprocess/hash/cap/gate) passam juntos."""
    ids = ("T2", "T3", "T4", "T5")
    results = {tid: run_scenario(tid) for tid in ids}
    failing = [tid for tid, r in results.items() if not r.passed]
    assert not failing, f"cenários adversariais falharam: {failing}"
