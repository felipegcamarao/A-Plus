"""
ContextSchema — passaporte canônico de cada projeto da Pipeline A+.

ADR-004 (Pydantic v2) + ADR-008 (naming canônico `context-[slug].md`).

Cobertura: GAP-NEW-016 (mapeamento RS→passo automatizado), GAP-NEW-026
(slug consistente), GAP-NEW-002 (drift detectado por `extra="forbid"`).

R-01 (compat-friendly): `RSEntry.id` aceita tanto formato curto (RS-007 —
herdado do Sentinel) quanto formato canônico futuro (RS-SEG-007). v4.0.0
poderá restringir ao formato canônico apenas.
"""
from __future__ import annotations

import re
import warnings
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AfterValidator,
    Field,
    field_validator,
)

from ._base import (
    StrictModel,
    TimestampedModel,
    absolute_path_validator,
    path_exists_validator,
    slug_validator,
)
from ._md_loader import validate_md_against_schema

# RS-XXX format compat-friendly:
#   - Curto: RS-007 (herdado do Sentinel, formato em uso)
#   - Canônico: RS-SEG-007, RS-AUTH-005 (formato futuro categorizado)
RS_ID_REGEX = re.compile(r"^RS-([A-Z]+-)?\d{3}$")
SCHEMA_VERSION_REGEX = re.compile(r"^\d+\.\d+\.\d+$")

TipoProjeto = Literal["CLI", "API", "SaaS", "FerramentaInterna", "AgenteIA"]
SeverityRS = Literal["critico", "medio", "baixo"]
PertinenciaRS = Literal["auth", "validation", "crypto", "logging", "transversal"]
ADRStatus = Literal["Aceito", "Rejeitado", "Substituído", "Proposto"]
ModoExecucaoPipeline = Literal["completo", "fast_track"]


class StackEntry(StrictModel):
    """Uma camada da stack técnica do projeto (e.g. backend, frontend, observabilidade)."""

    camada: str = Field(min_length=1, max_length=80)
    tecnologia: str = Field(min_length=1, max_length=120)
    versao: str = Field(min_length=1, max_length=40)
    justificativa: str = Field(min_length=1, max_length=500)


class RSEntry(StrictModel):
    """Requisito de segurança rastreado por id, severity e ponto de aplicação."""

    id: str
    descricao: str = Field(min_length=3, max_length=400)
    severity: SeverityRS
    criterio_aceitacao: str = Field(min_length=3, max_length=600)
    pertinencia: PertinenciaRS = "transversal"

    @field_validator("id")
    @classmethod
    def _validate_id(cls, v: str) -> str:
        if not RS_ID_REGEX.match(v):
            raise ValueError(
                f"RS id inválido: {v!r}. Esperado regex {RS_ID_REGEX.pattern} "
                "(ex: RS-007 ou RS-SEG-007)."
            )
        return v


class PipelinePosition(StrictModel):
    """Estado de avanço do projeto pelas fases canônicas (#00..#12).

    v5.0.0 — MB-05 (ADR-035/ADR-038): range ampliado le=10 → le=12. A fase
    terminal 12 (#12-Retrospective) nasce da renumeração linear; o schema
    aceita fase 12 antes de qualquer artefato migrado usá-la (antecipação de
    MB-08 por acoplamento atômico — DESC-MB05-PIPELINEPOS).

    v6.2.0 — MB-5/Q3 (REL-06, decisão aprovada no gate 1 do ciclo
    `engine-v620`): `fase_atual` APERTADA le=12 → le=7 — a v6 ESCREVE apenas
    0–7 (ADR-069, consolidação em 7 fases). Grep-prova registrada no
    implementation-log do ciclo (passo 5.5): nenhum código da engine, prompt
    vivo, template ou artefato vivo escreve `fase_atual` > 7; os únicos
    passaportes com fase 8–12 vivem sob `History-*/` de ciclos FECHADOS
    (dado histórico, sem consumidor — nenhum teste/helper os valida).
    `proxima_fase` e `fase_concluidas` PERMANECEM 0–12: são a janela de
    LEITURA da topologia v5 (ADR-069) — histórico legítimo de fases
    concluídas na numeração antiga.
    """

    fase_atual: int = Field(ge=0, le=7)
    fase_concluidas: list[int] = Field(default_factory=list)
    proxima_fase: int = Field(ge=0, le=12)

    @field_validator("fase_concluidas")
    @classmethod
    def _validate_fase_concluidas(cls, v: list[int]) -> list[int]:
        for n in v:
            if n < 0 or n > 12:
                raise ValueError(f"fase concluída fora do range 0-12: {n}")
        return v


_AbsoluteExistingDir = Annotated[
    Path,
    AfterValidator(absolute_path_validator),
    AfterValidator(path_exists_validator),
]


class ContextSchema(TimestampedModel):
    """Passaporte canônico do projeto (`context-[slug].md`).

    Validado por todos os agentes (#00..#12) ao iniciar.
    """

    nome_projeto: str = Field(min_length=3, max_length=100)
    slug: str
    caminho_projeto: _AbsoluteExistingDir
    tipo_projeto: TipoProjeto
    modo_execucao_pipeline: ModoExecucaoPipeline = Field(
        default="completo",
        description="ADR-025 — modo de execução escolhido pelo usuário na "
        "Fase 4 do #00-Brief-Agent. 'completo' = pipeline com #01-Brainstorm; "
        "'fast_track' = pula Brainstorm, escopo sintético gerado.",
    )
    restricoes: list[str] = Field(default_factory=list)
    stack_obrigatoria: list[StackEntry] = Field(default_factory=list)
    integracoes_obrigatorias: list[str] = Field(default_factory=list)
    requisitos_seguranca: list[RSEntry] = Field(default_factory=list)
    artefatos: dict[str, Path] = Field(default_factory=dict)
    pipeline_position: PipelinePosition
    run_id: UUID
    schema_version: str
    adrs: list[str] = Field(default_factory=list)

    @field_validator("slug")
    @classmethod
    def _validate_slug(cls, v: str) -> str:
        return slug_validator(v)

    @field_validator("schema_version")
    @classmethod
    def _validate_schema_version(cls, v: str) -> str:
        if not SCHEMA_VERSION_REGEX.match(v):
            raise ValueError(
                f"schema_version inválido: {v!r}. Esperado MAJOR.MINOR.PATCH (ex: 3.0.0)."
            )
        return v

    @field_validator("adrs")
    @classmethod
    def _validate_adrs(cls, v: list[str]) -> list[str]:
        adr_re = re.compile(r"^ADR-\d{3}$")
        for ref in v:
            if not adr_re.match(ref):
                raise ValueError(
                    f"ADR id inválido: {ref!r}. Esperado regex ^ADR-\\d{{3}}$ (ex: ADR-001)."
                )
        return v

    # --- I/O canônico (ADR-008) ---

    @classmethod
    def load(
        cls,
        project_path: Path,
        slug: str | None = None,
    ) -> "ContextSchema":
        """Resolve passaporte canônico (`context-[slug].md`).

        v4.0.0 (BREAKING — ADR-008): alias `context.md` REMOVIDO. Apenas
        `context-[slug].md` é aceito. Projetos pré-v4.0.0 com `context.md`
        migram manualmente (renomear + frontmatter — o script
        `migrate_v3_to_v4.py` foi aposentado no MB-8 v6.2.0).

        Args:
            project_path: pasta raiz do projeto (deve existir).
            slug: slug canônico (obrigatório).

        Raises:
            FileNotFoundError: se `context-[slug].md` não existir
                (com instrução clara de migração se `context.md` legacy detectado).
            ValueError: se `slug` ausente.
            pydantic.ValidationError: se o frontmatter não satisfizer o schema.
        """
        project_path = Path(project_path)
        if slug is None:
            raise ValueError(
                "ContextSchema.load v4.0.0 (BREAKING): parâmetro `slug` "
                "tornou-se obrigatório. Alias `context.md` removido (ADR-008). "
                "Use o slug canônico do projeto (`context-<slug>.md`)."
            )
        canonical = project_path / f"context-{slug}.md"
        if canonical.exists():
            return validate_md_against_schema(canonical, cls)

        legacy = project_path / "context.md"
        if legacy.exists():
            raise FileNotFoundError(
                f"❌ Passaporte canônico não encontrado: {canonical}\n"
                f"   ⚠️ Detectado `context.md` legacy (v3.x) em {project_path}.\n"
                f"   v4.0.0 BREAKING: alias removido (ADR-008). Migração manual:\n"
                f"   renomeie para `context-{slug}.md` e adicione `slug`/`schema_version`\n"
                f"   ao frontmatter. (O script `migrate_v3_to_v4.py` foi APOSENTADO no\n"
                f"   MB-8 v6.2.0 — 0 projeto v3.x restante; snapshot recuperável em\n"
                f"   `History/helpers-aposentados-v620/`.)"
            )

        raise FileNotFoundError(
            f"Passaporte canônico não encontrado: {canonical}"
        )
