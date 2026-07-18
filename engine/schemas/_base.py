"""
Base classes e validators reutilizáveis para os schemas Pydantic v2 do workspace.

ADR-004 (Pipeline A+ Evolução v3.1.0): Pydantic v2 é a linguagem única
de schemas executáveis. Todos os 11 schemas de artefato + MemoryEntrySchema
herdam de StrictModel ou TimestampedModel definidos aqui.

ADR-008 (naming canônico): `slug_validator` enforça regex `^[a-z0-9-]+$`
em todos os contextos onde slug aparece (Context, Escopo, ThreatModel,
PlanoIndex, MemoryEntry).
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict

SLUG_REGEX = re.compile(r"^[a-z0-9-]+$")
SLUG_MIN_LEN = 3
SLUG_MAX_LEN = 60


class StrictModel(BaseModel):
    """Base de todos os schemas: rejeita campos extras (anti-drift) e faz strip de strings.

    `extra="forbid"` faz Pydantic levantar `ValidationError` quando o YAML
    frontmatter de um artefato contém um campo não declarado no schema.
    Isso transforma drift de schema em falha imediata em vez de bug silencioso.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )


class TimestampedModel(StrictModel):
    """Adiciona created_at obrigatório e updated_at opcional.

    Usado por todos os artefatos persistidos (Context, Escopo, ThreatModel,
    PlanoIndex, ImplementationLog, etc.) onde rastrear data de criação e
    última edição é importante para auditoria.
    """

    created_at: datetime
    updated_at: datetime | None = None


def slug_validator(v: str) -> str:
    """Valida slug canônico (ADR-008): `^[a-z0-9-]+$`, len 3-60.

    Raises:
        ValueError: se o slug não corresponder ao regex ou estiver fora do range.
    """
    if not isinstance(v, str):
        raise ValueError(f"slug deve ser str, recebeu {type(v).__name__}")
    s = v.strip()
    if len(s) < SLUG_MIN_LEN or len(s) > SLUG_MAX_LEN:
        raise ValueError(
            f"slug deve ter entre {SLUG_MIN_LEN} e {SLUG_MAX_LEN} chars; recebeu len={len(s)}"
        )
    if not SLUG_REGEX.match(s):
        raise ValueError(
            f"slug inválido: {s!r}. Esperado regex {SLUG_REGEX.pattern} "
            "(apenas minúsculas, dígitos e hífen)."
        )
    return s


def path_exists_validator(v: Path) -> Path:
    """afterValidator: garante que o path aponta para um arquivo ou diretório existente."""
    if not isinstance(v, Path):
        v = Path(v)
    if not v.exists():
        raise ValueError(f"path não existe: {v}")
    return v


def absolute_path_validator(v: Path) -> Path:
    """afterValidator: garante que o path é absoluto (windows ou posix)."""
    if not isinstance(v, Path):
        v = Path(v)
    if not v.is_absolute():
        raise ValueError(f"path deve ser absoluto: {v}")
    return v
