"""Testes do BrainstormStateSchema (ADR-009 — Block 4 / Passo 4.4)."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from schemas.brainstorm_state_schema import (
    AlternativaEntry,
    BrainstormStateSchema,
    CapturaInicial,
    DeepDiveQA,
    PesquisaWeb,
    RefinamentoEntry,
)


def _now():
    return datetime.now(timezone.utc)


class TestBrainstormStateSchemaValid:
    # v5.6.0 (REL-03.1): asserts-eco de defaults podados (TS-01). Mantido apenas
    # o smoke de construção completa — único ponto que exercita o caminho de
    # aceitação de CapturaInicial/PesquisaWeb/RefinamentoEntry juntos.

    def test_state_full_pipeline_completo(self):
        cap = CapturaInicial(
            ideia_bruta="Queremos um SaaS de produtividade para freelancers",
            objetivo_principal="Centralizar tarefas, faturas e clientes",
            publico_alvo="Freelancers solo (devs, designers)",
        )
        qa = DeepDiveQA(
            dimensao="produto",
            pergunta="MVP foca em qual feature?",
            resposta_usuario="Tarefas + integração com calendário",
            decisao_derivada="MVP = Tarefas + Calendário (sem fatura na v1)",
        )
        pesq = PesquisaWeb(
            query="best stack saas freelancer 2026",
            fonte_url="https://example.com/article",
            resumo="Next.js 15 + Supabase é stack comum em 2026 para SaaS pequeno",
            relevancia="alta",
        )
        ref = RefinamentoEntry(
            item_refinado="MVP — Tarefas + Calendário",
            decisao_final="Aprovado conforme deep dive",
            gate_satisfacao_extrema=True,
        )
        s = BrainstormStateSchema(
            slug="produtividade-freela",
            run_id="run123abcd456ef",
            fase_atual="1e",
            captura_inicial=cap,
            deep_dive_qa=[qa],
            pesquisa_web=[pesq],
            refinamento=[ref],
            entregavel_path=None,
            created_at=_now(),
        )
        assert s.captura_inicial.objetivo_principal.startswith("Centralizar")
        assert s.deep_dive_qa[0].dimensao == "produto"


class TestBrainstormStateSchemaInvalid:

    def test_slug_invalido_levanta(self):
        with pytest.raises(Exception):
            BrainstormStateSchema(
                slug="Slug Inválido!",
                run_id="abcdef12345678",
                created_at=_now(),
            )

    def test_run_id_muito_curto_levanta(self):
        with pytest.raises(Exception):
            BrainstormStateSchema(
                slug="ok",
                run_id="abc",
                created_at=_now(),
            )

    def test_fase_invalida_levanta(self):
        with pytest.raises(Exception):
            BrainstormStateSchema(
                slug="ok-projeto",
                run_id="abcdef12345678",
                fase_atual="999",  # type: ignore[arg-type]
                created_at=_now(),
            )

    def test_extra_field_rejeitado(self):
        with pytest.raises(Exception):
            BrainstormStateSchema(
                slug="ok-projeto",
                run_id="abcdef12345678",
                created_at=_now(),
                campo_inexistente="x",  # type: ignore[call-arg]
            )

    def test_dimensao_invalida_levanta(self):
        with pytest.raises(Exception):
            DeepDiveQA(
                dimensao="lalala",  # type: ignore[arg-type]
                pergunta="?",
                resposta_usuario="x",
            )


class TestAlternativaDivergencia:
    """ADR-046 — motor de divergência: AlternativaEntry + campo aditivo + gate.

    v5.6.0 (REL-03.1): testes-eco de defaults/aceitação podados (TS-01) — a
    aceitação de estados legados 1.0.0/1.1.0 e das lentes válidas é coberta por
    tests/test_brainstorm_depth_gate.py (legacy_compat + diverse_lenses).
    """

    def test_lente_invalida_levanta(self):
        with pytest.raises(Exception):
            AlternativaEntry(
                lente_criativa="telepatia",  # type: ignore[arg-type]
                alternativa="x" * 12,
            )
