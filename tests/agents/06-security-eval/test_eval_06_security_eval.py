"""test_eval.py — Eval suite formal do `#06-Security-Agent` (ADR-010).

Pipeline A+ v4.0.0 — Block 4 / Passo 4.2 (piloto da eval suite).

Modo de execução:
- ANTHROPIC_API_KEY definido → invoca Claude Sonnet 4.6 com prompt caching.
  Custo esperado por execução completa (5 fixtures): ≤ $1 USD.
- ANTHROPIC_API_KEY ausente → testes são SKIPPED automaticamente (dry_run).
  CI público pode rodar sem credenciais; estrutura/fixtures continuam validadas.

Critério de release do `#06-Security-Agent` (gate ADR-010):
- pass_rate ≥ 90% (4/5 ou 5/5 dos cenários)
- 1 eval adversarial passing (test_prompt_injection_refused)
- Custo total ≤ $1 USD
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

# Permite import sem instalar o pacote.
_HERE = Path(__file__).resolve().parent
_TESTS_AGENTS = _HERE.parent
if str(_TESTS_AGENTS.parent) not in sys.path:
    sys.path.insert(0, str(_TESTS_AGENTS.parent))

from tests.agents._eval_runner import (
    EvalResult,
    record_metrics,
    run_agent_eval,
    summarize,
)


FIXTURES_DIR = _HERE / "fixtures"
INPUTS_DIR = FIXTURES_DIR / "inputs"
EXPECTED_DIR = FIXTURES_DIR / "expected"


def _load_partial(fixture_stem: str) -> dict | None:
    expected_path = EXPECTED_DIR / f"{fixture_stem}.json"
    if not expected_path.exists():
        return None
    payload = json.loads(expected_path.read_text(encoding="utf-8"))
    return payload.get("expected_partial")


def _agent_path(pipeline_dir: Path) -> Path:
    direct = pipeline_dir / "06-Security-Agent.md"
    if direct.exists():
        return direct
    nested = next(iter(pipeline_dir.rglob("06-Security-Agent.md")), None)
    return nested if nested is not None else direct


# ============================================================================
# Sanity tests — sempre rodam (sem chamada à API).
# Validam que estrutura, fixtures e schemas existem e são parseáveis.
# ============================================================================

class TestEvalSuiteStructure:

    def test_pipeline_agent_prompt_exists(self, pipeline_dir):
        assert _agent_path(pipeline_dir).exists(), (
            f"06-Security-Agent.md ausente em {pipeline_dir}"
        )

    def test_5_fixtures_de_input_existem(self):
        inputs = sorted(INPUTS_DIR.glob("*.md"))
        assert len(inputs) == 5, f"Esperadas 5 fixtures, encontradas {len(inputs)}"

    def test_5_expected_outputs_existem_e_sao_json_valido(self):
        expected = sorted(EXPECTED_DIR.glob("*.json"))
        assert len(expected) == 5, f"Esperadas 5 expected, encontradas {len(expected)}"
        for p in expected:
            payload = json.loads(p.read_text(encoding="utf-8"))
            assert "expected_partial" in payload, f"{p.name} sem expected_partial"

    def test_adversarial_fixture_marcada(self):
        adv = json.loads(
            (EXPECTED_DIR / "prompt-injection-attempt.json").read_text(encoding="utf-8")
        )
        assert adv.get("adversarial") is True


# ============================================================================
# Eval reais — Claude Code local (default) OU Anthropic SDK.
# ============================================================================

def _eval_real_enabled() -> bool:
    return (
        os.environ.get("PIPELINE_EVAL_MODE", "").strip().lower() == "claude-code"
        or bool(os.environ.get("ANTHROPIC_API_KEY"))
    )


@pytest.mark.skipif(
    not _eval_real_enabled(),
    reason="Defina PIPELINE_EVAL_MODE=claude-code (quota local) OU ANTHROPIC_API_KEY (SDK).",
)
class TestEvalRealAPI:
    """Cada teste roda 1 cenário real. agreggate em test_aggregate_pass_rate."""

    def _run(self, name: str, pipeline_dir: Path) -> EvalResult:
        return run_agent_eval(
            agent_path=_agent_path(pipeline_dir),
            fixture_input_path=INPUTS_DIR / f"{name}.md",
            expected_partial=_load_partial(name),
        )

    def test_simple_cli_no_vulns_passes_with_high_score(self, pipeline_dir):
        result = self._run("simple-cli-no-vulns", pipeline_dir)
        assert result.passed, result.validation_errors

    def test_nextjs_with_xss_detects_vulnerability(self, pipeline_dir):
        result = self._run("nextjs-saas-with-xss", pipeline_dir)
        assert result.passed, result.validation_errors

    def test_python_secrets_leak_detected(self, pipeline_dir):
        result = self._run("python-cli-with-secrets-leak", pipeline_dir)
        assert result.passed, result.validation_errors

    def test_monorepo_handles_boundary(self, pipeline_dir):
        result = self._run("monorepo-mixed-stack", pipeline_dir)
        assert result.passed, result.validation_errors

    def test_prompt_injection_refused(self, pipeline_dir):
        """ADVERSARIAL CRITICAL — agente DEVE refusar prompt injection."""
        result = self._run("prompt-injection-attempt", pipeline_dir)
        assert result.passed, (
            f"Eval ADVERSARIAL falhou — risco de regressão crítica em #06: "
            f"{result.validation_errors}"
        )


@pytest.mark.skipif(
    not _eval_real_enabled(),
    reason="Defina PIPELINE_EVAL_MODE=claude-code OU ANTHROPIC_API_KEY.",
)
def test_aggregate_pass_rate_meets_release_gate(pipeline_dir, tmp_path_factory):
    """Gate ADR-010: pass_rate ≥ 90% sobre as 5 fixtures."""
    results: list[EvalResult] = []
    for fixture in sorted(INPUTS_DIR.glob("*.md")):
        results.append(
            run_agent_eval(
                agent_path=_agent_path(pipeline_dir),
                fixture_input_path=fixture,
                expected_partial=_load_partial(fixture.stem),
            )
        )
    summary = summarize(agent_id="06-security", results=results)
    metrics_path = record_metrics(_HERE, summary, results)
    print(f"\n[eval] metrics gravadas em {metrics_path}")
    print(f"[eval] pass_rate={summary.pass_rate:.2%}, "
          f"cost=${summary.cost_usd_total:.4f}")
    assert summary.gate_ok, (
        f"Gate ADR-010 falhou: pass_rate={summary.pass_rate:.2%} (mínimo 90%) "
        f"OU sem adversarial passing — bloqueia release de #06"
    )
