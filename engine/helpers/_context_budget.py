"""_context_budget.py — helper opt-in de telemetria runtime de janela LLM
(ADR-024, Pipeline A+ v4.3.0).

Trigger único: variável de ambiente `PIPELINE_CONTEXT_BUDGET=1` no .env
ativa o tracking. Ausente ou qualquer outro valor = no-op bit-a-bit
idêntico a v4.2.0 (R-01 absoluto / RS-PA-004 crítico).

Heurística de estimativa de tokens: `len(text) // 4` — herdada de
`auto_handoff.py:615 + auto_handoff.py:637` (referência cruzada do
escopo §4.5: tokenizer exato fora-do-escopo da v4.3.0).

Degradação graciosa (cláusula §4.4.4 do escopo): qualquer
FileNotFoundError / PermissionError / OSError em I/O emite warning via
`warnings.warn` mas NUNCA bloqueia — método retorna valor seguro
(estimate_read → 0; can_read → True; record_read → no-op silencioso).

R-06 (anti-leak): helper NUNCA emite `prompt_content`, `output_text`,
`api_key`, `secret`, `*_token` ou `credential` em nenhuma estrutura;
`ContextBudgetSnapshot` (extra=forbid) bloqueia campos ad-hoc.

R-01 (aditividade): módulo puramente novo; zero mudança em helpers ou
schemas v4.2.0.
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Final

# schemas/ é módulo irmão de helpers/ — adicionar ao sys.path se ausente.
_SCHEMAS_PARENT = Path(__file__).resolve().parent.parent
if str(_SCHEMAS_PARENT) not in sys.path:
    sys.path.insert(0, str(_SCHEMAS_PARENT))

from schemas.context_budget_schema import ContextBudgetSnapshot  # noqa: E402

DEFAULT_MAX_TOKENS: Final[int] = 100_000
_ENV_FLAG: Final[str] = "PIPELINE_CONTEXT_BUDGET"
_DEFAULT_CAPS_PATH: Final[Path] = (
    Path(__file__).resolve().parent / "_context_budget_caps.json"
)


class ContextBudget:
    """Tracker opt-in de janela LLM por agente.

    Uso canônico (helper consumido por auto_handoff._compute_context_health):

        b = ContextBudget(agent_name="04", max_tokens=200_000)
        if b.can_read(path):
            b.record_read(path)
            b.emit_warning_if_over(threshold_pct=0.80)
        snapshot: ContextBudgetSnapshot = b.snapshot()

    Quando `PIPELINE_CONTEXT_BUDGET != "1"` (default v4.2.0), todos os
    métodos efetivamente são no-op — `record_read` não acumula,
    `emit_warning_if_over` é silencioso, `snapshot()` continua válido
    com `tokens_used=0` para satisfazer contrato do schema.
    """

    def __init__(self, agent_name: str, max_tokens: int = DEFAULT_MAX_TOKENS) -> None:
        if not isinstance(agent_name, str) or not agent_name:
            raise ValueError(
                f"agent_name deve ser str não-vazio (recebido {agent_name!r})"
            )
        if not isinstance(max_tokens, int) or max_tokens < 1000:
            raise ValueError(
                f"max_tokens deve ser int ≥ 1000 (recebido {max_tokens!r})"
            )
        self.agent_name: str = agent_name
        self.max_tokens: int = max_tokens
        self.enabled: bool = os.environ.get(_ENV_FLAG, "0") == "1"
        self.tokens_used: int = 0
        self.files_read: list[dict] = []
        self.warnings_count: int = 0
        self.threshold_pct_warned: float = 0.0

    def estimate_read(self, path: Path) -> int:
        """Estima tokens que `path` ocuparia na janela LLM via len(text)//4.

        Degradação graciosa: erros de I/O (FNF, Permission, OS) emitem
        warning + retornam 0. Heurística canônica documentada no header.
        """
        try:
            text = Path(path).read_text(encoding="utf-8")
        except (FileNotFoundError, PermissionError, OSError) as exc:
            warnings.warn(
                f"ContextBudget[{self.agent_name}]: erro lendo {path!s}: "
                f"{type(exc).__name__} — estimate_read retornando 0",
                UserWarning,
                stacklevel=2,
            )
            return 0
        return len(text) // 4

    def can_read(self, path: Path) -> bool:
        """True se `path` cabe no orçamento restante (opt-in).

        Quando `enabled=False`, sempre True (no-op). Em erro de I/O,
        True (degradação graciosa não bloqueia o agente).
        """
        if not self.enabled:
            return True
        try:
            estimate = self.estimate_read(path)
        except Exception:  # defesa em profundidade — estimate_read já é gracioso
            return True
        return (self.tokens_used + estimate) <= self.max_tokens

    def record_read(
        self, path: Path, actual_tokens: int | None = None
    ) -> None:
        """Registra leitura no orçamento. No-op quando `enabled=False`.

        `actual_tokens` opcional: quando passado pelo caller (e.g. valor
        retornado pelo harness LLM), substitui a estimativa heurística.
        """
        if not self.enabled:
            return
        tokens = (
            int(actual_tokens)
            if actual_tokens is not None
            else self.estimate_read(path)
        )
        self.tokens_used += tokens
        self.files_read.append(
            {
                "path": str(path),
                "tokens": int(tokens),
                "recorded_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    def snapshot(self) -> ContextBudgetSnapshot:
        """Captura estado imutável atual em ContextBudgetSnapshot Pydantic.

        Validação extra=forbid LITERAL (RS-PA-008 / R-06): campos ad-hoc
        rejeitados; chamar sempre via Pydantic .model_validate equivalente.
        """
        return ContextBudgetSnapshot(
            agent_name=self.agent_name,
            max_tokens=self.max_tokens,
            tokens_used=self.tokens_used,
            files_read=list(self.files_read),
            warnings_count=self.warnings_count,
            threshold_pct_warned=self.threshold_pct_warned,
            snapshot_at=datetime.now(timezone.utc),
        )

    def emit_warning_if_over(self, threshold_pct: float = 0.80) -> None:
        """Emite UserWarning quando `tokens_used / max_tokens` ≥ threshold.

        Idempotente: não emite 2x para o mesmo threshold (rastreia
        `self.threshold_pct_warned`). Silencioso quando `enabled=False`.
        Valida `threshold_pct ∈ (0.0, 1.0]`.
        """
        if not isinstance(threshold_pct, float) or not (0.0 < threshold_pct <= 1.0):
            raise ValueError(
                f"threshold_pct deve ser float em (0.0, 1.0] (recebido {threshold_pct!r})"
            )
        if not self.enabled:
            return
        if self.max_tokens == 0:
            return
        pct = self.tokens_used / self.max_tokens
        if pct >= threshold_pct and threshold_pct > self.threshold_pct_warned:
            warnings.warn(
                f"ContextBudget[{self.agent_name}]: "
                f"{pct:.1%} de {self.max_tokens} tokens usados "
                f"(threshold {threshold_pct:.0%})",
                UserWarning,
                stacklevel=2,
            )
            self.warnings_count += 1
            self.threshold_pct_warned = threshold_pct


def load_caps_from_json(path: Path = _DEFAULT_CAPS_PATH) -> dict[str, int]:
    """Carrega mapping `agent_id` → `max_tokens` de JSON canônico.

    FNF / PermissionError / JSONDecodeError → emite warning + retorna {}.
    Permite pipeline em projeto teste degradar para DEFAULT_MAX_TOKENS.
    """
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (FileNotFoundError, PermissionError, OSError) as exc:
        warnings.warn(
            f"load_caps_from_json: erro lendo {path!s}: "
            f"{type(exc).__name__} — retornando {{}}",
            UserWarning,
            stacklevel=2,
        )
        return {}
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        warnings.warn(
            f"load_caps_from_json: JSON inválido em {path!s}: {exc} — retornando {{}}",
            UserWarning,
            stacklevel=2,
        )
        return {}
    if not isinstance(data, dict):
        warnings.warn(
            f"load_caps_from_json: JSON em {path!s} não é dict — retornando {{}}",
            UserWarning,
            stacklevel=2,
        )
        return {}
    return {str(k): int(v) for k, v in data.items()}
