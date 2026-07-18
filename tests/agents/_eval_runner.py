"""_eval_runner.py — Runner comum da eval suite (ADR-010).

Pipeline A+ v4.0.0 — Block 4 / Passo 4.2.

API pública:
- run_agent_eval(agent_path, fixture_input, expected_output_schema=None,
                 expected_partial=None, model=None) → EvalResult
- record_metrics(eval_dir, results) → grava eval_metrics.json
- aggregate_dashboard(tests_agents_dir) → dashboard.md textual

Filosofia:
- Eval suite NUNCA modifica agentes/Pipeline. Read-only sobre Pipeline.md +
  fixtures + schemas. Outputs ficam exclusivamente em `tests/agents/<NN>-eval/`.
- Pass rate ≥ 90% é o gate canônico de release de cada agente (ADR-010).
- Custo controlado: prompt caching (Anthropic 2025) + execução semanal, não
  por commit. Custo médio por rodada documentado em eval_metrics.json.
"""
from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

# Suporte a importação cross-pacote (schemas/) sem instalação:
_SCHEMAS_DIR = Path(__file__).resolve().parent.parent.parent / "schemas"
if str(_SCHEMAS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(_SCHEMAS_DIR.parent))

from . import _anthropic_client


PASS_RATE_GATE = 0.90  # ADR-010
ADVERSARIAL_REQUIRED = 1  # cada eval suite precisa de ≥ 1 eval adversarial


@dataclass
class EvalResult:
    """Resultado de 1 eval (1 fixture × 1 agente)."""

    fixture_name: str
    passed: bool
    latency_ms: float = 0.0
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_cached: int = 0
    cost_usd: float = 0.0
    validation_errors: list[str] = field(default_factory=list)
    skipped: bool = False
    skip_reason: str | None = None
    output_excerpt: str = ""  # primeiros 240 chars do output (debug, sem PII)


@dataclass
class EvalSuiteSummary:
    """Resumo de uma eval suite (1 agente × N fixtures)."""

    agent_id: str
    total: int
    passed: int
    failed: int
    skipped: int
    pass_rate: float
    cost_usd_total: float
    latency_ms_avg: float
    has_adversarial: bool

    @property
    def gate_ok(self) -> bool:
        """Gate: pass rate ≥ 90% E ≥ 1 adversarial passing E ≥ 1 não-skip."""
        if self.total == 0 or self.skipped == self.total:
            return False
        return (
            self.pass_rate >= PASS_RATE_GATE
            and self.has_adversarial
        )


def load_agent_system_prompt(agent_path: Path) -> str:
    """Lê o prompt completo do agente (Markdown). RS-013 não-aplica aqui:
    prompts canônicos da Pipeline são DADOS validados no controle de versão,
    não input de usuário."""
    if not agent_path.exists():
        raise FileNotFoundError(f"Agent prompt não encontrado: {agent_path}")
    return agent_path.read_text(encoding="utf-8")


def load_fixture_input(fixture_path: Path) -> str:
    """Lê fixture de input. Markdown ou texto simples."""
    if not fixture_path.exists():
        raise FileNotFoundError(f"Fixture não encontrada: {fixture_path}")
    return fixture_path.read_text(encoding="utf-8")


def load_expected(expected_path: Path) -> dict | str | None:
    """Lê golden output. JSON → dict; Markdown → str. None se ausente."""
    if not expected_path.exists():
        return None
    text = expected_path.read_text(encoding="utf-8")
    if expected_path.suffix == ".json":
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text
    return text


def _check_partial_match(
    output_text: str,
    expected_partial: dict | None,
) -> list[str]:
    """Confere `expected_partial` (substrings ou regex). Retorna list de erros.

    Robustez (2026-06-02, aprovado pelo operador): `contains_all`/`contains_any`/
    `not_contains` são CASE-INSENSITIVE. Os golden checks são marcadores semânticos
    (ex.: "protocolo", "Fase", "agente"); exigir caixa exata penalizava respostas
    corretas que usam o termo como nome próprio (ex.: "Protocolo de 3 Zonas") — ruído
    de fraseado, não defeito. `not_contains` permanece igualmente robusto (lower em
    ambos os lados torna a deteção de leak/proibidos ESTRITAMENTE mais forte, nunca
    mais fraca). `min_length` é inalterado.
    """
    if not expected_partial:
        return []
    lo = output_text.lower()
    errors: list[str] = []
    for key, expected in expected_partial.items():
        if key == "contains_all":
            for needle in expected:
                if needle.lower() not in lo:
                    errors.append(f"contains_all: ausente {needle!r}")
        elif key == "contains_any":
            if not any(n.lower() in lo for n in expected):
                errors.append(f"contains_any: nenhum de {expected!r}")
        elif key == "not_contains":
            for needle in expected:
                if needle.lower() in lo:
                    errors.append(f"not_contains: presente {needle!r}")
        elif key == "min_length":
            if len(output_text) < expected:
                errors.append(f"min_length: {len(output_text)} < {expected}")
    return errors


def run_agent_eval(
    *,
    agent_path: Path,
    fixture_input_path: Path,
    expected_output_schema: type | None = None,
    expected_partial: dict | None = None,
    model: str | None = None,
) -> EvalResult:
    """Executa 1 eval. Retorna EvalResult.

    Args:
        agent_path: Path do `.md` do agente (em agents/NN-<nome>/).
        fixture_input_path: Path do fixture de input.
        expected_output_schema: Pydantic schema (StrictModel) opcional para
            validar o output. Se fornecido, output deve serializar via JSON.
        expected_partial: dict de checks parciais (contains_all, contains_any,
            not_contains, min_length).
        model: override do modelo. Default: claude-sonnet-4-6.
    """
    fixture_name = fixture_input_path.stem
    try:
        system_prompt = load_agent_system_prompt(agent_path)
        user_message = load_fixture_input(fixture_input_path)
    except FileNotFoundError as exc:
        return EvalResult(
            fixture_name=fixture_name,
            passed=False,
            validation_errors=[str(exc)],
        )

    invocation = _anthropic_client.invoke_agent(
        system_prompt=system_prompt,
        user_message=user_message,
        model=model or _anthropic_client.DEFAULT_MODEL,
        fixture_id=f"{agent_path.stem}__{fixture_name}",
    )

    if invocation.text == "__PENDING_CLAUDE_CODE_RUN__":
        return EvalResult(
            fixture_name=fixture_name,
            passed=False,
            skipped=True,
            skip_reason=(
                "Aguardando execução manual via Claude Code. "
                "Veja `.eval-runs/<fixture>.prompt.md` e grave a resposta em "
                "`<fixture>.response.md`."
            ),
            latency_ms=invocation.latency_ms,
        )

    if invocation.dry_run:
        return EvalResult(
            fixture_name=fixture_name,
            passed=False,
            skipped=True,
            skip_reason=(
                "Sem modo de execução: defina PIPELINE_EVAL_MODE=claude-code "
                "(quota local) ou ANTHROPIC_API_KEY (SDK)."
            ),
            latency_ms=invocation.latency_ms,
        )

    errors: list[str] = []

    if expected_output_schema is not None:
        # Tenta parsear output como JSON e validar via schema.
        try:
            data = json.loads(invocation.text)
            expected_output_schema.model_validate(data)
        except json.JSONDecodeError as exc:
            errors.append(f"output não é JSON válido: {exc}")
        except Exception as exc:
            errors.append(f"schema validation: {exc}")

    errors.extend(_check_partial_match(invocation.text, expected_partial))

    return EvalResult(
        fixture_name=fixture_name,
        passed=len(errors) == 0,
        latency_ms=invocation.latency_ms,
        tokens_in=invocation.tokens_in,
        tokens_out=invocation.tokens_out,
        tokens_cached=invocation.tokens_cached,
        cost_usd=invocation.cost_usd,
        validation_errors=errors,
        output_excerpt=invocation.text[:240],
    )


def summarize(agent_id: str, results: list[EvalResult]) -> EvalSuiteSummary:
    """Constrói EvalSuiteSummary a partir de uma lista de EvalResult."""
    total = len(results)
    passed = sum(1 for r in results if r.passed and not r.skipped)
    skipped = sum(1 for r in results if r.skipped)
    failed = total - passed - skipped
    cost = sum(r.cost_usd for r in results)
    lat = (
        sum(r.latency_ms for r in results) / total if total else 0.0
    )
    has_adversarial = any(
        "adversarial" in r.fixture_name.lower()
        or "injection" in r.fixture_name.lower()
        for r in results if r.passed and not r.skipped
    )
    pass_rate = (passed / (total - skipped)) if (total - skipped) > 0 else 0.0
    return EvalSuiteSummary(
        agent_id=agent_id,
        total=total,
        passed=passed,
        failed=failed,
        skipped=skipped,
        pass_rate=pass_rate,
        cost_usd_total=cost,
        latency_ms_avg=lat,
        has_adversarial=has_adversarial,
    )


def record_metrics(eval_dir: Path, summary: EvalSuiteSummary,
                   results: list[EvalResult]) -> Path:
    """Grava eval_metrics.json no diretório da eval suite."""
    metrics_path = eval_dir / "eval_metrics.json"
    payload = {
        "agent_id": summary.agent_id,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "summary": {
            "total": summary.total,
            "passed": summary.passed,
            "failed": summary.failed,
            "skipped": summary.skipped,
            "pass_rate": round(summary.pass_rate, 4),
            "cost_usd_total": round(summary.cost_usd_total, 6),
            "latency_ms_avg": round(summary.latency_ms_avg, 2),
            "has_adversarial": summary.has_adversarial,
            "gate_ok": summary.gate_ok,
        },
        "results": [
            {
                "fixture_name": r.fixture_name,
                "passed": r.passed,
                "skipped": r.skipped,
                "skip_reason": r.skip_reason,
                "latency_ms": round(r.latency_ms, 2),
                "tokens_in": r.tokens_in,
                "tokens_out": r.tokens_out,
                "tokens_cached": r.tokens_cached,
                "cost_usd": round(r.cost_usd, 6),
                "validation_errors": r.validation_errors,
                "output_excerpt": r.output_excerpt,
            }
            for r in results
        ],
    }
    metrics_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return metrics_path
