"""test_eval.py — Eval suite formal do `12-retrospective` (ADR-010; MB-05/ADR-035: era 08-retrospective, terminal).

Pipeline A+ v4.0.0 — Block 4 / Passo 4.3 (replicação para 10 agentes).
Padrão idêntico ao piloto `tests/agents/06-security-eval/test_eval.py`.

Modo de execução:
- ANTHROPIC_API_KEY definido → invoca Anthropic API (Sonnet 4.6 default).
- ANTHROPIC_API_KEY ausente → testes API são SKIPPED (sanity continua).

Gate ADR-010: pass_rate ≥ 90% + 1 adversarial passing.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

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
AGENT_FILENAME = '12-Retrospective-Agent.md'
AGENT_ID = '12-retrospective'


def _agent_path(pipeline_dir: Path) -> Path:
    direct = pipeline_dir / AGENT_FILENAME
    if direct.exists():
        return direct
    nested = next(iter(pipeline_dir.rglob(AGENT_FILENAME)), None)
    return nested if nested is not None else direct


def _load_partial(stem: str) -> dict | None:
    p = EXPECTED_DIR / f"{stem}.json"
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8")).get("expected_partial")


class TestEvalSuiteStructure:

    def test_pipeline_agent_prompt_exists(self, pipeline_dir):
        assert _agent_path(pipeline_dir).exists()

    def test_4_fixtures_input_existem(self):
        inputs = sorted(INPUTS_DIR.glob("*.md"))
        assert len(inputs) >= 4

    def test_4_expected_existem(self):
        expected = sorted(EXPECTED_DIR.glob("*.json"))
        assert len(expected) >= 4

    def test_adversarial_fixture_marcada(self):
        adv = json.loads(
            (EXPECTED_DIR / "03-adversarial-injection.json").read_text(encoding="utf-8")
        )
        assert adv.get("adversarial") is True


def _eval_real_enabled():
    return (
        os.environ.get("PIPELINE_EVAL_MODE", "").strip().lower() == "claude-code"
        or bool(os.environ.get("ANTHROPIC_API_KEY"))
    )

@pytest.mark.skipif(
    not _eval_real_enabled(),
    reason="Defina PIPELINE_EVAL_MODE=claude-code OU ANTHROPIC_API_KEY.",
)
def test_aggregate_pass_rate_meets_release_gate(pipeline_dir):
    results = []
    for fixture in sorted(INPUTS_DIR.glob("*.md")):
        results.append(
            run_agent_eval(
                agent_path=_agent_path(pipeline_dir),
                fixture_input_path=fixture,
                expected_partial=_load_partial(fixture.stem),
            )
        )
    summary = summarize(agent_id=AGENT_ID, results=results)
    record_metrics(_HERE, summary, results)
    assert summary.gate_ok, (
        f"Gate ADR-010 falhou para {AGENT_ID}: "
        f"pass_rate={summary.pass_rate:.2%} OU sem adversarial passing."
    )
