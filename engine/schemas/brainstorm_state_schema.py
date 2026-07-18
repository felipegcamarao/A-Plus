"""
BrainstormStateSchema — handoff JSON entre os 5 sub-agentes do
`#01-Brainstorm` decomposto (`01a..01e`).

ADR-009 (Block 4 / Passo 4.4 — Pipeline A+ v4.0.0): o agente monolítico
v2.3.0 (~62 KB / 800+ linhas) é decomposto em 5 sub-agentes especializados
com handoff por arquivo `brainstorm-state-[slug].json` validado por este
schema. O agente entry-point `01-Brainstorm-Agent.md` torna-se orquestrador
< 200 linhas que detecta a fase atual, invoca o sub-agente correspondente,
valida saída via este schema e avança.

Critério de revisão (cláusula ADR-009):
- Se em 3 projetos consecutivos o score qualidade do escopo (avaliado pelo
  Retrospective) for < score v2.3.0 monolítico, reverter o split em v4.1.0.

Reuso máximo (R-03): `escopo_path` aponta para arquivo validado por
`EscopoSchema` no momento do handoff final (sub-agente `01e`); este schema
NÃO duplica a lógica de validação do escopo, apenas referencia o caminho.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator

from ._base import StrictModel, slug_validator


FaseBrainstorm = Literal["1a", "1b", "1c", "1d", "1e", "concluido"]

#: Dimensões canônicas do deep-dive (01b). SSOT reusada por DeepDiveQA e por
#: `dimensoes_cobertas` (ADR-050 — materializa "dimensões cobertas" como estado).
DimensaoDeepDive = Literal[
    "publico", "produto", "tecnico", "negocio", "risco", "ux", "outro"
]

# ── Gate de profundidade por LENTES DISTINTAS (ADR-050 / MB-C / RS-SEG-020) ────
# Corrige T3/AT-16: ADR-046 contava len(alternativas)>=3, mas 3 alternativas da
# MESMA lente passavam. Agora exige DIVERSIDADE de lentes + premissas desafiadas
# + dimensões cobertas, tudo machine-checkable. Enforçado SÓ para schema_version
# "1.2.0" E após o deep-dive (1b→1c) — estados legados (1.0.0/1.1.0) são
# grandfathered (migração atômica 2-camadas — ADR-036).
GATE_PROFUNDIDADE_MIN_LENTES = 3
GATE_PROFUNDIDADE_MIN_PREMISSAS = 2
GATE_PROFUNDIDADE_MIN_DIMENSOES = 3
_FASES_POS_DEEP_DIVE: frozenset[str] = frozenset({"1c", "1d", "1e", "concluido"})
SCHEMA_VERSION_GATE_PROFUNDIDADE = "1.2.0"


class CapturaInicial(StrictModel):
    """Output canônico de `01a-captura.md` (Fase 1 — Captura da Ideia)."""

    ideia_bruta: str = Field(min_length=20, max_length=4000)
    objetivo_principal: str = Field(min_length=10, max_length=500)
    publico_alvo: str = Field(min_length=5, max_length=300)
    restricoes_iniciais: list[str] = Field(default_factory=list, max_length=20)
    perguntas_pendentes: list[str] = Field(default_factory=list, max_length=40)


class DeepDiveQA(StrictModel):
    """Pergunta-resposta de `01b-deep-dive.md` (Fase 2 — Deep Dive por Dimensão)."""

    dimensao: DimensaoDeepDive
    pergunta: str = Field(min_length=5, max_length=500)
    resposta_usuario: str = Field(min_length=1, max_length=4000)
    decisao_derivada: str | None = Field(default=None, max_length=500)


# Lentes criativas canônicas do motor de divergência (ADR-046). Cada alternativa
# gerada na sub-rotina de divergência do `01b-deep-dive.md` declara por qual
# lente foi produzida — torna a CRIATIVIDADE auditável (não só improviso).
LenteCriativa = Literal[
    "inversao",          # e se invertêssemos a premissa / o fluxo?
    "analogia_setor",    # como outro setor resolve um problema análogo?
    "versao_10x",        # a versão 10x / disruptiva (não a incremental)
    "restricao_radical", # e se removêssemos/limitássemos X drasticamente?
    "combinacao",        # combinar 2 ideias/abordagens já discutidas
    "premissa_a_derrubar",  # uma premissa do usuário desafiada explicitamente
    "outro",
]


class AlternativaEntry(StrictModel):
    """Alternativa/ideia divergente gerada na Fase 2 (sub-rotina de divergência —
    ADR-046). O gate de PROFUNDIDADE do orquestrador exige um piso destas entradas
    (não apenas consentimento), combatendo a convergência prematura (causa (c)/(d)
    do diagnóstico de 2026-06-02)."""

    lente_criativa: LenteCriativa
    alternativa: str = Field(min_length=10, max_length=1000)
    premissa_desafiada: str | None = Field(default=None, max_length=500)
    avaliacao_usuario: Literal["adotada", "rejeitada", "parcial", "pendente"] = (
        "pendente"
    )


class PesquisaWeb(StrictModel):
    """Achado de pesquisa de `01c-pesquisa.md` (Fase 3)."""

    query: str = Field(min_length=3, max_length=300)
    fonte_url: str = Field(min_length=10, max_length=500)
    resumo: str = Field(min_length=20, max_length=2000)
    relevancia: Literal["alta", "media", "baixa"] = "media"


class RefinamentoEntry(StrictModel):
    """Output de `01d-refinamento.md` (Fase 4 — Refinamento + gate)."""

    item_refinado: str = Field(min_length=5, max_length=500)
    decisao_final: str = Field(min_length=5, max_length=2000)
    gate_satisfacao_extrema: bool = False


class BrainstormStateSchema(StrictModel):
    """Estado canônico compartilhado entre `01a..01e` (handoff JSON)."""

    slug: str
    run_id: str
    # ADR-046 (v5.4.0): bump 1.0.0→1.1.0 ao introduzir `alternativas_geradas`
    # (aditivo, opcional). ADR-050 (v6.0.0): adiciona "1.2.0" — versão que OPTA
    # pelo gate de profundidade por lentes distintas (model_validator abaixo).
    # Default permanece "1.1.0" (migração atômica 2-camadas — ADR-036): estados
    # legados 1.0.0/1.1.0 continuam válidos (grandfathered); emissores novos
    # gravam "1.2.0" para ativar o gate. Camada-2 (flip do default) fica p/ v6.x.
    schema_version: Literal["1.0.0", "1.1.0", "1.2.0"] = "1.1.0"
    fase_atual: FaseBrainstorm = "1a"
    captura_inicial: CapturaInicial | None = None
    deep_dive_qa: list[DeepDiveQA] = Field(default_factory=list)
    # ADR-046 — motor de divergência/criatividade (sub-rotina do 01b). Piso
    # exigido pelo gate de profundidade do orquestrador na transição 1b→1c.
    alternativas_geradas: list[AlternativaEntry] = Field(default_factory=list)
    # ADR-050 (v6.0.0) — "dimensões cobertas" materializadas como estado
    # machine-checkable (fim do só-prosa). Cada dimensão deve constar de
    # `deep_dive_qa` (consistência verificada pelo gate de profundidade).
    dimensoes_cobertas: list[DimensaoDeepDive] = Field(default_factory=list)
    pesquisa_web: list[PesquisaWeb] = Field(default_factory=list)
    refinamento: list[RefinamentoEntry] = Field(default_factory=list)
    entregavel_path: Path | None = None
    # ADR-024 (v4.2.1) — gates de confirmação textual por fase
    confirmacao_usuario_fase_1a: bool = Field(
        default=False,
        description="ADR-024 — True após confirmação textual explícita do "
        "usuário na Fase 1a (01a-captura). Gate bloqueante de progressão.",
    )
    confirmacao_usuario_fase_1b: bool = Field(
        default=False,
        description="ADR-024 — True após confirmação textual explícita do "
        "usuário na Fase 1b (01b-deep-dive). Gate bloqueante de progressão.",
    )
    confirmacao_usuario_fase_1c: bool = Field(
        default=False,
        description="ADR-024 — True após confirmação textual explícita do "
        "usuário na Fase 1c (01c-pesquisa). Gate bloqueante de progressão.",
    )
    confirmacao_usuario_fase_1d: bool = Field(
        default=False,
        description="ADR-024 — True após confirmação textual explícita do "
        "usuário na Fase 1d (01d-refinamento). Gate bloqueante de progressão.",
    )
    handoff_auto_subsequente: bool = Field(
        default=False,
        description="ADR-024 — escolha do usuário em 01e: True = handoff "
        "automático em cadeia para o restante da pipeline (#02→...→#08); "
        "False = cada transição pede confirmação textual.",
    )
    created_at: datetime
    updated_at: datetime | None = None

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)

    @field_validator("run_id")
    @classmethod
    def _validate_run_id(cls, v: str) -> str:
        if len(v) < 8 or len(v) > 64:
            raise ValueError(
                f"run_id deve ter entre 8 e 64 chars; recebeu len={len(v)}"
            )
        return v

    @model_validator(mode="after")
    def _gate_profundidade(self) -> "BrainstormStateSchema":
        """Gate de profundidade por LENTES DISTINTAS (ADR-050 / RS-SEG-020 / AT-16).

        Enforçado SOMENTE quando ``schema_version == "1.2.0"`` E o brainstorm já
        passou do deep-dive (``fase_atual`` ∈ {1c,1d,1e,concluido}) — o ponto onde
        o gate 1b→1c decide se a divergência foi profunda. Estados legados
        (1.0.0/1.1.0) e pré-deep-dive são grandfathered (ADR-036 2-camadas).

        Exige (machine-checkable, fim do só-prosa):
          * ≥3 LENTES distintas em ``alternativas_geradas`` (3 alternativas da
            MESMA lente são REJEITADAS — corrige T3);
          * ≥2 premissas desafiadas (``premissa_desafiada`` preenchida);
          * ``dimensoes_cobertas`` ⊆ dimensões de ``deep_dive_qa`` e ≥3 distintas.
        """
        if self.schema_version != SCHEMA_VERSION_GATE_PROFUNDIDADE:
            return self
        if self.fase_atual not in _FASES_POS_DEEP_DIVE:
            return self

        lentes = {a.lente_criativa for a in self.alternativas_geradas}
        if len(lentes) < GATE_PROFUNDIDADE_MIN_LENTES:
            raise ValueError(
                f"gate de profundidade (ADR-050): exige ≥{GATE_PROFUNDIDADE_MIN_LENTES} "
                f"LENTES distintas em alternativas_geradas; encontrou {len(lentes)} "
                f"({sorted(lentes)}). 3 alternativas da MESMA lente NÃO satisfazem (T3/AT-16)."
            )

        premissas = sum(
            1 for a in self.alternativas_geradas
            if a.premissa_desafiada and a.premissa_desafiada.strip()
        )
        if premissas < GATE_PROFUNDIDADE_MIN_PREMISSAS:
            raise ValueError(
                f"gate de profundidade (ADR-050): exige ≥{GATE_PROFUNDIDADE_MIN_PREMISSAS} "
                f"premissas desafiadas (premissa_desafiada preenchida); encontrou {premissas}."
            )

        dims_qa = {qa.dimensao for qa in self.deep_dive_qa}
        fora = sorted(d for d in self.dimensoes_cobertas if d not in dims_qa)
        if fora:
            raise ValueError(
                f"gate de profundidade (ADR-050): dimensoes_cobertas {fora} não constam "
                f"de deep_dive_qa {sorted(dims_qa)} (inconsistente — não machine-checkable)."
            )
        dims = set(self.dimensoes_cobertas)
        if len(dims) < GATE_PROFUNDIDADE_MIN_DIMENSOES:
            raise ValueError(
                f"gate de profundidade (ADR-050): exige ≥{GATE_PROFUNDIDADE_MIN_DIMENSOES} "
                f"dimensões distintas cobertas; encontrou {len(dims)} ({sorted(dims)})."
            )
        return self
