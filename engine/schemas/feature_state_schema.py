"""feature_state_schema.py — estado por projeto do ciclo (REL-05.1 / ciclo memoria-v610).

Schema executável de `features-[slug].json` — a fonte de verdade do encerramento
de um ciclo da Pipeline A+ v6.1.0. O envelope nasce na fase Plan (24 CAs com
`passes=false`) e as fases Execute/Verify SÓ podem alternar os 3 campos mutáveis
(`passes`, `verificado_por`, `commit_ref`) via `helpers.feature_state.toggle_passes`
(guard toggle-only — RS-FST-001). Os demais campos (`id`, `descricao`,
`criterio_verificavel`) são DADO do plano (3 zonas, ADR-005) e IMUTÁVEIS após a
criação — o gate do orquestrador verifica isso por diff estrutural (RS-GRD-006).

Invariantes (herdadas de `StrictModel` + validators locais):
  * `extra="forbid"` — campo desconhecido = ValidationError (anti-drift);
  * `id` no padrão nativo `CA-NN` (PROC-01 do ciclo memoria-v610);
  * `descricao` ASCII e sem backticks (INJ-09 — o conteúdo é lido por sessões
    LLM futuras; backtick é vetor de elevação dado→instrução);
  * `criterio_verificavel` obrigatório e substantivo (min 10 chars) — feature
    sem critério testável é rejeitada por construção;
  * `passes=True` EXIGE `verificado_por` preenchido (anti conclusão-prematura:
    ninguém marca verde sem assinar a fase que verificou);
  * `verificado_por` restrito às fases v6 que verificam (execute/verify/
    review/retrospective) ou None.
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import Field, field_validator, model_validator

from ._base import StrictModel, slug_validator

#: Padrão nativo dos ids de critério de aceite (PROC-01 do ciclo memoria-v610).
FEATURE_ID_REGEX = re.compile(r"^CA-\d{2}$")

#: Versão de schema no formato semver estrito.
SCHEMA_VERSION_REGEX = re.compile(r"^\d+\.\d+\.\d+$")

#: Fases v6 autorizadas a assinar uma verificação de feature.
VerificadoPor = Literal["execute", "verify", "review", "retrospective"]

#: Os TRÊS únicos campos mutáveis de uma feature após a criação (RS-FST-001).
#: Qualquer outra mudança é mutação estrutural não-autorizada (RS-GRD-006).
MUTABLE_FEATURE_FIELDS: frozenset[str] = frozenset(
    {"passes", "verificado_por", "commit_ref"}
)


def _reject_backticks_and_non_ascii(field_name: str, v: str) -> str:
    """Valida texto destinado a leitura por LLMs futuros: ASCII puro e sem backticks.

    INJ-09: backtick em conteúdo canônico é vetor clássico de injection quando o
    texto for re-lido como contexto. ASCII evita mojibake cross-console (Windows
    cp1252) no estado de recovery.
    """
    if "`" in v:
        raise ValueError(f"{field_name} não pode conter backticks (INJ-09): {v[:60]!r}")
    if not v.isascii():
        raise ValueError(f"{field_name} deve ser ASCII puro: {v[:60]!r}")
    return v


class FeatureEntry(StrictModel):
    """Uma feature/critério de aceite do ciclo (linha de `features`).

    `id`/`descricao`/`criterio_verificavel` são imutáveis pós-Plan (dado do
    plano); `passes`/`verificado_por`/`commit_ref` são o estado de verificação,
    mutável SOMENTE via `helpers.feature_state.toggle_passes`.
    """

    id: str
    descricao: str = Field(min_length=1)
    criterio_verificavel: str = Field(min_length=10)
    passes: bool
    verificado_por: VerificadoPor | None = None
    commit_ref: str | None = None

    @field_validator("id")
    @classmethod
    def _id_ca_nn(cls, v: str) -> str:
        if not FEATURE_ID_REGEX.match(v):
            raise ValueError(
                f"id de feature inválido: {v!r}. Esperado o padrão nativo "
                f"{FEATURE_ID_REGEX.pattern} (PROC-01, ex.: CA-01)."
            )
        return v

    @field_validator("descricao", "criterio_verificavel")
    @classmethod
    def _texto_canonico(cls, v: str, info) -> str:
        return _reject_backticks_and_non_ascii(info.field_name, v)

    @model_validator(mode="after")
    def _passes_exige_verificador(self) -> "FeatureEntry":
        if self.passes and self.verificado_por is None:
            raise ValueError(
                f"feature {self.id}: passes=true exige verificado_por preenchido "
                "(anti conclusão-prematura — RS-FST-001); commit_ref pode ser null "
                "quando o commit ainda não existe, mas a fase verificadora nunca."
            )
        return self


class FeatureStateSchema(StrictModel):
    """Envelope de `features-[slug].json` (estado por projeto, REL-05.1).

    Formato: {slug, schema_version, features: [FeatureEntry, ...]}.
    Mutado exclusivamente por `helpers.feature_state` (escrita atômica
    temp + os.replace — RS-ATM-004).
    """

    slug: str
    schema_version: str
    features: list[FeatureEntry] = Field(min_length=1)

    @field_validator("slug")
    @classmethod
    def _slug_ok(cls, v: str) -> str:
        return slug_validator(v)

    @field_validator("schema_version")
    @classmethod
    def _semver(cls, v: str) -> str:
        if not SCHEMA_VERSION_REGEX.match(v):
            raise ValueError(
                f"schema_version inválida: {v!r}. Esperado semver X.Y.Z."
            )
        return v

    @model_validator(mode="after")
    def _ids_unicos(self) -> "FeatureStateSchema":
        seen: set[str] = set()
        dupes: list[str] = []
        for f in self.features:
            if f.id in seen:
                dupes.append(f.id)
            seen.add(f.id)
        if dupes:
            raise ValueError(f"ids de feature duplicados: {sorted(set(dupes))}")
        return self

    # ── consultas puras (sem I/O) ─────────────────────────────────────────
    def feature_ids(self) -> list[str]:
        """Ids na ordem do arquivo (estável para mensagens de erro)."""
        return [f.id for f in self.features]

    def pending_ids(self) -> list[str]:
        """Ids com passes=false — insumo do gate de encerramento (100% ou desvio)."""
        return [f.id for f in self.features if not f.passes]
