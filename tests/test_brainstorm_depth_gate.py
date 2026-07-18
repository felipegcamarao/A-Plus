"""Gate de profundidade por lentes distintas (MB-C / ADR-050, RS-SEG-020/AT-16).

Prova: (1) 3 alternativas da MESMA lente são REJEITADAS em 1.2.0 pós-deep-dive;
(2) dimensões/premissas são machine-checkable; (3) estados legados (1.0.0/1.1.0)
continuam válidos (grandfathered — ADR-036). R-01 verde.

NOTA v6.2.0 (MB-8/Lote B, GO gate 4 2026-07-03/04): os 3 testes da migração
forward (seção 4.3) saíram JUNTO com `helpers/_migrations.py` — migração
MB-C/ADR-050 CONCLUÍDA por vacuidade (0 arquivo brainstorm-state*.json legado
no workspace; snapshot em History/helpers-aposentados-v620/). O gate de
profundidade em si (RS-SEG-020) permanece integral — brainstorm é MANTER.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from schemas.brainstorm_state_schema import (
    AlternativaEntry,
    BrainstormStateSchema,
    DeepDiveQA,
)


def _now():
    return datetime.now(timezone.utc)


def _qa(dim, n=1):
    return DeepDiveQA(dimensao=dim, pergunta=f"pergunta {dim} {n}?", resposta_usuario=f"resposta {n}")


def _alt(lente, premissa=None):
    return AlternativaEntry(
        lente_criativa=lente, alternativa="x" * 15, premissa_desafiada=premissa
    )


def _deep_state(**over):
    """Estado 1.2.0 profundo e VÁLIDO (3 lentes distintas, 2 premissas, 3 dims)."""
    base = dict(
        slug="proj-deep",
        run_id="abcdef12345678",
        schema_version="1.2.0",
        fase_atual="1c",
        deep_dive_qa=[_qa("publico", 1), _qa("produto", 2), _qa("tecnico", 3)],
        alternativas_geradas=[
            _alt("inversao", "o usuário quer uma UI"),
            _alt("versao_10x", "a solução precisa ser um app"),
            _alt("analogia_setor"),
        ],
        dimensoes_cobertas=["publico", "produto", "tecnico"],
        created_at=_now(),
    )
    base.update(over)
    return base


# ── 4.1 — rejeição mesma-lente ────────────────────────────────────────────────
def test_depth_gate_rejects_same_lens():
    with pytest.raises(ValueError, match="LENTES distintas"):
        BrainstormStateSchema(**_deep_state(
            alternativas_geradas=[
                _alt("inversao", "p1"), _alt("inversao", "p2"), _alt("inversao"),
            ],
        ))


def test_depth_gate_accepts_diverse_lenses():
    s = BrainstormStateSchema(**_deep_state())
    assert s.schema_version == "1.2.0"
    assert len({a.lente_criativa for a in s.alternativas_geradas}) >= 3


def test_depth_gate_requires_two_premissas():
    with pytest.raises(ValueError, match="premissas desafiadas"):
        BrainstormStateSchema(**_deep_state(
            alternativas_geradas=[
                _alt("inversao", "p1"), _alt("versao_10x"), _alt("analogia_setor"),
            ],
        ))


# ── 4.2 — dimensões machine-checkable ─────────────────────────────────────────
def test_depth_gate_dimensions_checkable():
    # dimensão fora de deep_dive_qa → rejeitada (inconsistência)
    with pytest.raises(ValueError, match="não constam"):
        BrainstormStateSchema(**_deep_state(
            dimensoes_cobertas=["publico", "produto", "negocio"],  # negocio não está no QA
        ))
    # menos de 3 dimensões distintas → rejeitada
    with pytest.raises(ValueError, match="dimensões distintas"):
        BrainstormStateSchema(**_deep_state(
            deep_dive_qa=[_qa("publico", 1), _qa("produto", 2)],
            dimensoes_cobertas=["publico", "produto"],
        ))


# ── 4.3 — compat legado (grandfathered) ───────────────────────────────────────
def test_depth_gate_legacy_compat():
    # estado 1.1.0 com 3 alternativas da MESMA lente em 1c → AINDA VÁLIDO (legado)
    s = BrainstormStateSchema(
        slug="proj-legado",
        run_id="abcdef12345678",
        schema_version="1.1.0",
        fase_atual="1c",
        alternativas_geradas=[_alt("inversao"), _alt("inversao"), _alt("inversao")],
        created_at=_now(),
    )
    assert s.schema_version == "1.1.0"
    # 1.0.0 idem
    assert BrainstormStateSchema(
        slug="proj-min", run_id="abcdef12345678", schema_version="1.0.0",
        fase_atual="concluido", created_at=_now(),
    ).schema_version == "1.0.0"


def test_depth_gate_skips_pre_deep_dive():
    # 1.2.0 mas ainda em 1a/1b (antes do gate) → não enforça (alternativas vazias)
    s = BrainstormStateSchema(
        slug="proj-min", run_id="abcdef12345678", schema_version="1.2.0",
        fase_atual="1b", created_at=_now(),
    )
    assert s.fase_atual == "1b"


# ── 4.3 — migração forward (ADR-036): APOSENTADA no MB-8/Lote B v6.2.0 ───────
# (3 testes saíram com helpers/_migrations.py — concluída por vacuidade; ver
#  nota no docstring do módulo e History/helpers-aposentados-v620/_migrations.py)


# ── 4.4 — gate integrado ──────────────────────────────────────────────────────
def test_brainstorm_depth_gate():
    # caminho feliz
    assert BrainstormStateSchema(**_deep_state())
    # mesma-lente rejeitada
    with pytest.raises(ValueError):
        BrainstormStateSchema(**_deep_state(
            alternativas_geradas=[_alt("inversao", "a"), _alt("inversao", "b"), _alt("inversao")]
        ))
    # legado preservado
    assert BrainstormStateSchema(
        slug="proj-min", run_id="abcdef12345678", schema_version="1.1.0",
        fase_atual="1c",
        alternativas_geradas=[_alt("inversao"), _alt("inversao"), _alt("inversao")],
        created_at=_now(),
    )
