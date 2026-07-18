"""
ObservabilityReportSchema — output canônico do `#07-Observability-Agent`.

ADR-028 (Pipeline A+ v4.4.0 — F44-04): canoniza o agente top-level OPCIONAL
`#07-Observability` (pós-#06-Security, pré-#08-Staff) que instrumenta o
**produto entregue** (não a Pipeline) com OpenTelemetry/Prometheus/Grafana
skeleton OSS. Schema produzido como output canônico do agente.

Princípios canônicos (R-08 + RS-PA-008 CRÍTICO):
- `model_config = ConfigDict(extra="forbid")` LITERAL — herdado de StrictModel.
  Bloqueia qualquer campo não declarado (defesa-em-profundidade vs leak de
  `prompt_content` / `api_key` / `secret` / `*_token` — cláusula §13.7).
- Validator `_no_secret_leak` em `recommendations` bloqueia strings com
  padrão de credencial mesmo que o caller passe valor disfarçado.
- `instrumentation_inventory` é list[dict] (inventário do que já está
  instrumentado no produto-alvo); items NÃO podem conter chaves proibidas.

Pipeline A+ v4.4.0 — Bloco 06 / F44-04.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from pydantic import Field, field_validator

from ._base import StrictModel

# Pattern de leak (RS-PA-008 CRÍTICO + cláusula §13.7).
# Match exato OU em composições "prefix_word_suffix" — espelha
# `FORBIDDEN_FIELD_PATTERNS` de `safelog_schema.py` (R-06 INALTERADA).
# Para strings em recommendations (texto livre), usamos boundary "[\s_-]"
# (espaço também). Para chaves de dict (identifiers), usamos "[_-]".
_FORBIDDEN_KEY_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)(^|[_-])prompt[_-]?content([_-]|$)"),
    re.compile(r"(?i)(^|[_-])output[_-]?text([_-]|$)"),
    re.compile(r"(?i)(^|[_-])api[_-]?key([_-]|$)"),
    re.compile(r"(?i)(^|[_-])secret([_-]|$|_value)"),
    re.compile(r"(?i)(^|[_-])password([_-]|$)"),
    re.compile(r"(?i)(^|[_-])credential([_-]|$)"),
    re.compile(r"(?i)(^|[_-])bearer[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])auth[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])access[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])refresh[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])session[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])private[_-]?key([_-]|$)"),
    re.compile(r"(?i)(^|[_-])database[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])openai[_-]?token([_-]|$)"),
    re.compile(r"(?i)(^|[_-])anthropic[_-]?token([_-]|$)"),
)

# Patterns para texto livre (recommendations) — incluem espaço como boundary.
_FORBIDDEN_TEXT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)(^|[\s_-])prompt[_-]?content([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])output[_-]?text([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])api[_-]?key([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])secret([\s_-]|$|_value|[:=])"),
    re.compile(r"(?i)(^|[\s_-])password([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])credential([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])bearer[_-]?token([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])auth[_-]?token([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])access[_-]?token([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])refresh[_-]?token([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])session[_-]?token([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])private[_-]?key([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])database[_-]?token([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])openai[_-]?token([\s_-]|$|[:=])"),
    re.compile(r"(?i)(^|[\s_-])anthropic[_-]?token([\s_-]|$|[:=])"),
    # Patterns "var=valor" comuns em strings adversariais
    re.compile(r"(?i)\b(api[_-]?key|secret|token|password)\s*[:=]"),
    re.compile(r"\bsk-[A-Za-z0-9]{6,}"),
)

# Backwards-compat: nome agregado mantido para grep histórico.
_FORBIDDEN_FIELD_PATTERNS: tuple[re.Pattern[str], ...] = (
    _FORBIDDEN_KEY_PATTERNS + _FORBIDDEN_TEXT_PATTERNS
)

_SLUG_REGEX = re.compile(r"^[a-z0-9-]+$")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _string_has_leak(s: str) -> str | None:
    """Retorna o pattern matched (str descritiva) ou None se limpo.

    Defesa-em-profundidade (RS-PA-008) — usada pelo validator
    `_no_secret_leak` em `recommendations` (texto livre).
    """
    for pat in _FORBIDDEN_TEXT_PATTERNS:
        if pat.search(s):
            return pat.pattern
    return None


def _key_has_leak(k: str) -> str | None:
    """Retorna pattern matched ou None se chave (identifier) é limpa.

    Usada por `_no_leak_in_inventory` para chaves de dict.
    """
    for pat in _FORBIDDEN_KEY_PATTERNS:
        if pat.search(k):
            return pat.pattern
    return None


class ObservabilityReportSchema(StrictModel):
    """Output canônico do `#07-Observability-Agent` (F44-04 — ADR-028).

    Campos canônicos (7):
      - project_slug         : str, regex `^[a-z0-9-]+$`, len 3..80.
      - instrumentation_inventory : list[dict] (inventário, 0..100 itens).
      - otel_config          : str | None, YAML gerado por
                               `_observability_skeleton.generate_otel_config`.
      - prometheus_skeleton  : str | None, YAML gerado por
                               `_observability_skeleton.generate_prometheus_skeleton`.
      - grafana_dashboard    : str | None, JSON gerado por
                               `_observability_skeleton.generate_grafana_dashboard`.
      - recommendations      : list[str], bullets canônicos (0..50,
                               cada item len 10..500).
      - generated_at         : datetime UTC.

    Defesas (RS-PA-008 + R-06 + cláusula §13.7):
      1. `extra="forbid"` LITERAL via StrictModel — campo desconhecido =>
         ValidationError (rejeita `prompt_content`, `api_key`, etc.).
      2. `_no_secret_leak` em recommendations bloqueia strings adversariais
         disfarçando segredos no payload de bullets.
      3. `_no_leak_in_inventory` em instrumentation_inventory bloqueia
         chaves proibidas em items do inventário.
    """

    project_slug: str = Field(min_length=3, max_length=80)
    instrumentation_inventory: list[dict[str, Any]] = Field(
        default_factory=list, max_length=100
    )
    otel_config: str | None = Field(default=None, max_length=20_000)
    prometheus_skeleton: str | None = Field(default=None, max_length=20_000)
    grafana_dashboard: str | None = Field(default=None, max_length=40_000)
    recommendations: list[str] = Field(default_factory=list, max_length=50)
    generated_at: datetime = Field(default_factory=_utcnow)

    @field_validator("project_slug")
    @classmethod
    def _validate_project_slug(cls, v: str) -> str:
        if not _SLUG_REGEX.match(v):
            raise ValueError(
                f"project_slug inválido: {v!r}. Esperado regex "
                f"{_SLUG_REGEX.pattern} (apenas minúsculas, dígitos, hífen)."
            )
        return v

    @field_validator("recommendations")
    @classmethod
    def _no_secret_leak(cls, v: list[str]) -> list[str]:
        """RS-PA-008 CRÍTICO: rejeita strings com padrão de credencial.

        Defesa-em-profundidade — `sanitize_for_output` (`_sanitize.py`) já
        deveria ter rodado upstream, mas aqui o schema bloqueia mesmo se o
        caller esqueceu de sanitizar.
        """
        cleaned: list[str] = []
        for idx, item in enumerate(v):
            if not isinstance(item, str):
                raise ValueError(
                    f"recommendations[{idx}] deve ser str, recebeu "
                    f"{type(item).__name__}"
                )
            s = item.strip()
            if len(s) < 10:
                raise ValueError(
                    f"recommendations[{idx}] muito curto (len={len(s)}, "
                    "mínimo 10 chars)."
                )
            if len(s) > 500:
                raise ValueError(
                    f"recommendations[{idx}] muito longo (len={len(s)}, "
                    "máximo 500 chars)."
                )
            leak = _string_has_leak(s)
            if leak is not None:
                raise ValueError(
                    f"recommendations[{idx}] contém padrão de credencial "
                    f"(pattern={leak!r}). Veja RS-PA-008 / cláusula §13.7 — "
                    "não vaze prompt_content / api_key / secret / *_token."
                )
            cleaned.append(s)
        return cleaned

    @field_validator("instrumentation_inventory")
    @classmethod
    def _no_leak_in_inventory(
        cls, v: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """RS-PA-008 (cont.): rejeita chaves proibidas dentro do inventário."""
        for idx, item in enumerate(v):
            if not isinstance(item, dict):
                raise ValueError(
                    f"instrumentation_inventory[{idx}] deve ser dict, "
                    f"recebeu {type(item).__name__}"
                )
            for key in item.keys():
                k = str(key)
                leak = _key_has_leak(k)
                if leak is not None:
                    raise ValueError(
                        f"instrumentation_inventory[{idx}] chave proibida: "
                        f"{k!r} (pattern={leak!r}). RS-PA-008 / §13.7."
                    )
        return v

    @field_validator("generated_at")
    @classmethod
    def _generated_at_utc(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v
