"""MB-E (Pipeline A+ v6.0.0 — ADR-053): decomposição do 08-Staff (84KB) em
orquestrador-fino + 5 sub-agentes, com contrato (schema/nome/handoff) preservado.

- 6.3 — `test_staff_contract_preserved`: StaffReviewSchema, nome do artefato e handoff 08→09 INALTERADOS.
- 6.6 — `test_staff_decomposition`: orquestrador ≤200 linhas + 5 sub-specs <5120B + roteamento.
"""
from __future__ import annotations

import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parent.parent / "engine"
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

import helpers.prompt_lint as pl  # noqa: E402
from schemas.staff_review_schema import RecommendationEntry, StaffReviewSchema  # noqa: E402

_AGENTS = Path(__file__).resolve().parent.parent / "History" / "agents-v5.3.0" / "08-staff"
_ORCH = _AGENTS / "08-Staff-Agent.md"
_SUBSPECS = [
    "08a-scan-multidim.md",
    "08b-security-delta.md",
    "08c-codebase-health.md",
    "08d-surgery.md",
    "08e-scoring-consolidation.md",
]


# ─────────────────────────────────────────────────────────────────────
# 6.3 — Contrato preservado bit-a-bit (schema + nome de artefato + handoff)
# ─────────────────────────────────────────────────────────────────────

def test_staff_contract_preserved():
    """INV-053-03/04: StaffReviewSchema, o nome `relatorio-staff-{slug}.md` e o handoff
    08-staff→09-docs permanecem INALTERADOS após a decomposição (ADR-053)."""
    # Schema: campos canônicos exatos (drift = falha imediata).
    assert set(StaffReviewSchema.model_fields) == {
        "slug", "pontos_fortes", "pontos_criticos", "recomendacoes",
        "score_global", "aprovado", "created_at", "updated_at",
    }
    assert set(RecommendationEntry.model_fields) == {
        "titulo", "descricao", "prioridade", "esforco", "blast_radius", "arquivos_afetados",
    }
    # Uma instância mínima válida continua validando (contrato vivo).
    inst = StaffReviewSchema(
        slug="proj-x", score_global=7.5, aprovado=True,
        created_at="2026-06-16T00:00:00Z",
    )
    assert inst.score_global == 7.5

    orch = _ORCH.read_text(encoding="utf-8")
    # Nome do artefato canônico preservado; o token stale `staff-review-<slug>.md` foi removido (6.4).
    assert "relatorio-staff-{slug}.md" in orch
    assert "staff-review-<slug>.md" not in orch
    # Handoff terminal preservado: previous=08-staff, next=09-docs.
    assert 'previous_agent="08-staff"' in orch
    assert 'next_agent="09-docs"' in orch
    assert "StaffReviewSchema" in orch


def test_staff_prefix_canonical_in_handoff():
    """O prefixo `08-staff` continua canônico em auto_handoff (handoff 08→09 não quebra)."""
    from helpers.auto_handoff import _CANONICAL_AGENT_PREFIXES
    assert "08-staff" in _CANONICAL_AGENT_PREFIXES


# ─────────────────────────────────────────────────────────────────────
# 6.6 — Decomposição: orquestrador-fino + 5 sub-specs sob o cap + roteamento
# ─────────────────────────────────────────────────────────────────────

def test_staff_decomposition():
    """INV-053-01/02/06: orquestrador existe e ≤200 linhas; 5 sub-specs existem <5120B,
    cada uma com `parent: 08-Staff-Agent`; o orquestrador roteia para os 5."""
    assert _ORCH.exists(), "08-Staff-Agent.md (orquestrador) deve continuar existindo"
    n_lines = len(_ORCH.read_text(encoding="utf-8").splitlines())
    assert n_lines <= pl.ORCHESTRATOR_LINE_CAP, f"orquestrador {n_lines}L > {pl.ORCHESTRATOR_LINE_CAP}"

    orch = _ORCH.read_text(encoding="utf-8")
    for name in _SUBSPECS:
        p = _AGENTS / name
        assert p.exists(), f"sub-spec ausente: {name}"
        size = p.stat().st_size
        assert size < pl.SUBAGENT_BYTE_CAP, f"{name} = {size}B >= cap {pl.SUBAGENT_BYTE_CAP}"
        assert "parent: 08-Staff-Agent" in p.read_text(encoding="utf-8"), f"{name} sem parent"
        assert name in orch, f"orquestrador não roteia para {name}"
    # Sequência de fases canônica roteada.
    assert "scan_parallel" in orch and "surgery" in orch and "consolidation" in orch


def test_staff_in_decomposed_orchestrators():
    """08-staff foi registrado como orquestrador decomposto → cap de linhas ativo (ADR-053)."""
    assert "08-staff" in pl.DECOMPOSED_ORCHESTRATORS


def test_staff_subspecs_not_over_cap():
    """Os 5 novos sub-agentes 08a-e NÃO entram na lista de violações de cap (nenhum NOVO over-cap)."""
    over = pl.over_cap_ids()
    for sub in ["08a-scan-multidim", "08b-security-delta", "08c-codebase-health",
                "08d-surgery", "08e-scoring-consolidation"]:
        assert sub not in over, f"{sub} acima do cap — reduza o sub-spec"
