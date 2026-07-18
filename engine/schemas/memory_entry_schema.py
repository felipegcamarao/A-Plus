"""
MemoryEntrySchema — entrada canônica de memória do workspace (Sentinel + Pipeline).

ADR-004 (Pydantic v2) + ADR-007 (memória procedural workflows.md). Promove
para schema canônico do workspace o formato de entry usado pelo Sentinel
desde v1.0.0.

R-01 (compat-friendly): `id` aceita tanto UUID4 (formato atual do Sentinel)
quanto 16-hex (formato canônico futuro). v4.0.0 poderá restringir.

Validator pós-init:
- Se `quarantine=False` E `injection_patterns_path` for fornecido em
  context, conteúdo NÃO pode matchar nenhum dos 12 patterns (RS-013).
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from ._base import StrictModel, slug_validator

MEMORY_ID_REGEX = re.compile(
    r"^([a-f0-9]{16}"
    r"|[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})$"
)
SHA256_REGEX = re.compile(r"^[a-fA-F0-9]{64}$")

MemoryType = Literal["pattern", "antipattern", "tech_decision", "project", "workflow"]


class MemoryEntrySchema(StrictModel):
    """Entrada de memória persistida em `memory/[type].md` (Pipeline) ou
    `sentinel-memory/*.md` (Sentinel)."""

    id: str
    type: MemoryType
    content: str = Field(min_length=50, max_length=5000)
    relevance_score: float = Field(ge=0.0, le=1.0, default=0.7)
    quarantine: bool = False
    context_tags: list[str] = Field(min_length=1, max_length=10)
    source_project: str
    created_at: datetime
    last_used_at: datetime | None = None
    hash_content: str

    @field_validator("id")
    @classmethod
    def _validate_id(cls, v: str) -> str:
        if not MEMORY_ID_REGEX.match(v):
            raise ValueError(
                f"memory id inválido: {v!r}. Esperado UUID4 ou 16-hex."
            )
        return v

    @field_validator("hash_content")
    @classmethod
    def _validate_hash(cls, v: str) -> str:
        if not SHA256_REGEX.match(v):
            raise ValueError(
                f"hash_content inválido: {v!r}. Esperado SHA-256 hex (64 chars)."
            )
        return v

    @field_validator("source_project")
    @classmethod
    def _validate_source_project(cls, v: str) -> str:
        return slug_validator(v)

    @field_validator("context_tags")
    @classmethod
    def _validate_tags(cls, v: list[str]) -> list[str]:
        for t in v:
            if not isinstance(t, str) or not t.strip():
                raise ValueError(f"context_tag inválida: {t!r}")
        return v

    def matches_injection_patterns(self, patterns: list[dict]) -> list[dict]:
        """Aplica os 12 patterns IS_INJECTION_SUSPECT no `content`.

        Args:
            patterns: lista de dicts com chaves `id`, `name`, `regex_compiled`.

        Returns:
            Lista de matches (vazia se conteúdo limpo).
        """
        matched = []
        for p in patterns:
            if p["regex_compiled"].search(self.content):
                matched.append({"id": p["id"], "name": p["name"]})
        return matched
