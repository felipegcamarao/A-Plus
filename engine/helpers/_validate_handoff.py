#!/usr/bin/env python3
"""_validate_handoff.py — gate Pydantic executável pre-write.

ADR-011 (Sentinel v1.1.0): substitui instrução LLM por validação determinística
de artefatos canônicos contra os schemas Pydantic v2 da Pipeline A+ (Block 2).

Contrato:
    validate_artifact(path: Path, schema: Type[BaseModel]) -> HandoffValidationResult

- Result pattern (não levanta para o caller).
- Detecta formato (Markdown frontmatter | JSON | YAML puro) por heurística.
- Carrega APENAS via yaml.safe_load / json.loads (RS-013).
- HandoffValidationResult anti-leak: type-check rejeita campos sensíveis (RS-017).
- Caller decide bloqueio + emite log via safelog.py (RS-015).

Não-objetivos:
- NÃO escreve em disco.
- NÃO emite log próprio (responsabilidade do caller).
- NÃO suporta artefatos com múltiplos blocos YAML separados por `---` no body.
"""
from __future__ import annotations

__version__ = "1.0.0"

import json
import re
from pathlib import Path
from typing import NamedTuple, Type

import yaml
from pydantic import BaseModel, ValidationError

# F10 / Delta v1.1 (A1): ErrorCode vive em `_error_codes.py` (módulo-folha sem
# deps). Import dual-mode (pacote/alias sentinel_helpers → relativo; script →
# bare). Desacoplar de `helpers.auto_handoff` elimina a colisão de nome
# `helpers`/`schemas` quando este módulo é reusado a partir de projetos-
# consumidores com pacotes locais homônimos (cadeia de reuso não puxa schemas.*).
try:
    from ._error_codes import ErrorCode  # modo pacote / alias sentinel_helpers
except ImportError:  # pragma: no cover - modo script (engine/helpers em sys.path[0])
    from _error_codes import ErrorCode

# RS-017: campos proibidos em HandoffValidationResult (anti-leak).
_FORBIDDEN_FIELDS = {
    "prompt_content",
    "output_text",
    "api_key",
    "secret",
    "password",
    "token",
    "access_token",
    "refresh_token",
    "credential",
}

_FRONTMATTER_RE = re.compile(
    r"^---\s*\n(?P<yaml>.*?)\n---\s*\n(?P<body>.*)$",
    re.DOTALL,
)


class HandoffValidationResult(NamedTuple):
    """Resultado imutável da validação. Anti-leak por convenção.

    Invariantes:
      - ok == (len(errors) == 0)
      - artifact_path é absoluto canonicalizado
      - schema_name == schema.__name__
      - errors / warnings são listas de strings (sem objetos pydantic crus)
      - error_code (F10): None quando ok=True; ErrorCode.VALIDATION_FAIL quando
        ok=False (qualquer falha do gate de validação — razão granular em errors).
        Diagnóstico canônico padronizado; rótulo fixo (sem dado de runtime →
        anti-leak SEG-MIG-04/R-06).
    """

    ok: bool
    artifact_path: str
    schema_name: str
    errors: list[str]
    warnings: list[str]
    error_code: "ErrorCode | None" = None


def _detect_and_parse(content: str) -> tuple[dict, str | None]:
    """Detecta formato e retorna (parsed_dict, warning_se_houver)."""
    stripped = content.lstrip()
    # JSON puro
    if stripped.startswith("{"):
        return json.loads(stripped), None
    # Markdown com YAML frontmatter
    m = _FRONTMATTER_RE.match(content)
    if m:
        parsed = yaml.safe_load(m.group("yaml")) or {}
        if not isinstance(parsed, dict):
            raise ValueError(
                f"frontmatter YAML não é dict (tipo={type(parsed).__name__})"
            )
        return parsed, None
    # YAML puro (sem `---`)
    parsed = yaml.safe_load(content)
    if not isinstance(parsed, dict):
        raise ValueError(
            f"conteúdo não é dict (tipo={type(parsed).__name__})"
        )
    return parsed, "formato yaml-puro detectado (sem frontmatter)"


def _format_errors(exc: ValidationError) -> list[str]:
    """Serializa ValidationError em strings opacas (sem repr do payload)."""
    out: list[str] = []
    for err in exc.errors(include_url=False, include_context=False):
        loc = ".".join(str(p) for p in err.get("loc", []))
        msg = err.get("msg", "validation error")
        typ = err.get("type", "value_error")
        out.append(f"[{typ}] {loc}: {msg}")
    return out


def _ensure_no_forbidden(result: HandoffValidationResult) -> None:
    """Raise se algum campo do result tiver valor que cheira a credencial.

    Defesa de pista — nunca deveria acontecer porque o construtor é controlado.
    """
    for field in result._fields:
        val = getattr(result, field)
        if isinstance(val, str):
            low = val.lower()
            for fb in _FORBIDDEN_FIELDS:
                if fb in low:
                    raise RuntimeError(
                        f"_validate_handoff: campo {field!r} contém termo proibido"
                    )


def validate_artifact(
    path: Path, schema: Type[BaseModel]
) -> HandoffValidationResult:
    """Valida `path` contra `schema`. Result pattern. Não escreve. Não loga.

    Args:
      path: Path absoluto para artefato (.md, .json, .yaml).
      schema: subclasse de pydantic.BaseModel.

    Returns:
      HandoffValidationResult com ok / errors / warnings.
    """
    apath = str(Path(path).resolve())
    sname = schema.__name__

    if not Path(path).exists():
        return HandoffValidationResult(
            ok=False,
            artifact_path=apath,
            schema_name=sname,
            errors=[f"[file_not_found] {apath}"],
            warnings=[],
            error_code=ErrorCode.VALIDATION_FAIL,
        )

    try:
        content = Path(path).read_text(encoding="utf-8")
    except Exception as exc:  # I/O ou decode
        return HandoffValidationResult(
            ok=False,
            artifact_path=apath,
            schema_name=sname,
            errors=[f"[io_error] {type(exc).__name__}: {exc}"],
            warnings=[],
            error_code=ErrorCode.VALIDATION_FAIL,
        )

    warnings: list[str] = []
    try:
        parsed, w = _detect_and_parse(content)
        if w:
            warnings.append(w)
    except (yaml.YAMLError, json.JSONDecodeError, ValueError) as exc:
        return HandoffValidationResult(
            ok=False,
            artifact_path=apath,
            schema_name=sname,
            errors=[f"[parse_error] {type(exc).__name__}: {exc}"],
            warnings=warnings,
            error_code=ErrorCode.VALIDATION_FAIL,
        )

    # RS-014: respeitar quarantine no frontmatter
    if isinstance(parsed, dict) and parsed.get("quarantine") is True:
        warnings.append(
            "artefato em quarentena (quarantine: true) — validação pulada"
        )
        return HandoffValidationResult(
            ok=False,
            artifact_path=apath,
            schema_name=sname,
            errors=[
                "[quarantined] artefato em quarentena; valide só após liberação"
            ],
            warnings=warnings,
            error_code=ErrorCode.VALIDATION_FAIL,
        )

    try:
        schema.model_validate(parsed)
    except ValidationError as exc:
        return HandoffValidationResult(
            ok=False,
            artifact_path=apath,
            schema_name=sname,
            errors=_format_errors(exc),
            warnings=warnings,
            error_code=ErrorCode.VALIDATION_FAIL,
        )

    result = HandoffValidationResult(
        ok=True,
        artifact_path=apath,
        schema_name=sname,
        errors=[],
        warnings=warnings,
    )
    _ensure_no_forbidden(result)
    return result
