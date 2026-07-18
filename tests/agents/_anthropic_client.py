"""_anthropic_client.py — Wrapper de invocação de agente Pipeline A+.

ADR-010 (eval suite formal). v4.0.1 — modos de invocação:

1. **Modo Claude Code local (default em workspaces VS Code):** quando a
   variável `PIPELINE_EVAL_MODE=claude-code` (ou simplesmente quando
   estiver rodando dentro de uma sessão Claude Code com transcript
   acessível) o client grava 1 arquivo de prompt por fixture em
   `tests/agents/<NN>-eval/.runs/<fixture>.prompt.md` e 1 arquivo de
   captura `<fixture>.response.md`. A sessão Claude Code lê o prompt,
   executa o agente, escreve a resposta — e o test_eval valida via
   `expected_partial`. Custo: zero token externo, usa a quota da
   sessão Claude Code.

2. **Modo Anthropic SDK (legacy/automated):** se `ANTHROPIC_API_KEY`
   estiver definido E `PIPELINE_EVAL_MODE != "claude-code"` → invoca
   diretamente via `anthropic` SDK com prompt caching.

3. **Modo dry-run:** sem credencial e sem flag claude-code → skip.
"""
from __future__ import annotations

import hashlib
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_MODEL = "claude-sonnet-4-6"
DEFAULT_MAX_TOKENS = 4096
DEFAULT_TEMPERATURE = 0.0  # determinístico para evals


@dataclass
class EvalInvocation:
    """Resultado bruto de 1 invocação de agente (API, Claude Code local, ou dry-run)."""

    text: str
    model: str
    latency_ms: float
    tokens_in: int
    tokens_out: int
    tokens_cached: int = 0
    cost_usd: float = 0.0
    dry_run: bool = False
    mode: str = "anthropic-sdk"  # "anthropic-sdk" | "claude-code-local" | "dry-run"
    raw_response: dict | None = field(default=None, repr=False)


def _eval_mode() -> str:
    """Resolve o modo de execução conforme env vars.

    Ordem de precedência:
    1. PIPELINE_EVAL_MODE=claude-code → modo local (quota Claude Code)
    2. ANTHROPIC_API_KEY presente     → modo Anthropic SDK
    3. caso contrário                 → dry-run (skip)
    """
    explicit = os.environ.get("PIPELINE_EVAL_MODE", "").strip().lower()
    if explicit == "claude-code":
        return "claude-code-local"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic-sdk"
    return "dry-run"


def _is_dry_run() -> bool:
    """True quando nenhum modo de execução real está disponível."""
    return _eval_mode() == "dry-run"


def _claude_code_local_invoke(
    *, system_prompt: str, user_message: str, model: str,
    fixture_id: str | None = None,
) -> EvalInvocation:
    """Modo Claude Code local — grava prompt+resposta como arquivos.

    O client grava o prompt completo em `<eval_dir>/.runs/<fixture>.prompt.md`
    e espera ler a resposta de `<eval_dir>/.runs/<fixture>.response.md`. Se a
    resposta não existir ainda, retorna EvalInvocation com text=marker
    `__PENDING_CLAUDE_CODE_RUN__` — o test_eval pula e instrui o usuário
    a executar o protocolo de eval manual (ver CONTRIBUTING.md
    seção "Eval via Claude Code local").

    O dir `.runs/` é resolvido pela env `PIPELINE_EVAL_RUNS_DIR` (default:
    `<cwd>/.eval-runs/`).
    """
    started = time.monotonic()
    runs_dir = Path(
        os.environ.get("PIPELINE_EVAL_RUNS_DIR")
        or (Path.cwd() / ".eval-runs")
    )
    runs_dir.mkdir(parents=True, exist_ok=True)

    fid = fixture_id or hashlib.sha1(
        (system_prompt[:200] + "|" + user_message[:200]).encode("utf-8")
    ).hexdigest()[:12]

    prompt_path = runs_dir / f"{fid}.prompt.md"
    response_path = runs_dir / f"{fid}.response.md"

    if not prompt_path.exists():
        prompt_path.write_text(
            "<!-- AUTO-GERADO PELA EVAL SUITE — NÃO EDITAR MANUALMENTE.\n"
            "     Para executar este eval na sessão Claude Code:\n"
            "     1. Abra este arquivo no VS Code.\n"
            "     2. Cole no chat: 'Execute o agente abaixo e grave a resposta em "
            f"{response_path.name} (sem nada além da resposta do agente).'\n"
            "     3. Após a resposta ser gravada, re-rode o pytest. -->\n\n"
            "## SYSTEM PROMPT (Pipeline agent)\n\n"
            "```\n"
            + system_prompt
            + "\n```\n\n"
            "## USER MESSAGE (fixture)\n\n"
            "```\n"
            + user_message
            + "\n```\n",
            encoding="utf-8",
        )

    if not response_path.exists():
        return EvalInvocation(
            text="__PENDING_CLAUDE_CODE_RUN__",
            model=model,
            latency_ms=(time.monotonic() - started) * 1000,
            tokens_in=0,
            tokens_out=0,
            mode="claude-code-local",
            dry_run=True,  # tratado como skip pelo runner
        )

    text = response_path.read_text(encoding="utf-8")
    # Aproximação tokens (~1.33 tokens/word) — sem custo, apenas para dashboard
    tokens_out_aprox = int(len(text.split()) * 1.33)
    return EvalInvocation(
        text=text,
        model=model,
        latency_ms=(time.monotonic() - started) * 1000,
        tokens_in=0,  # quota Claude Code, sem cobrança via env
        tokens_out=tokens_out_aprox,
        cost_usd=0.0,
        mode="claude-code-local",
    )


def _estimate_cost_usd(model: str, tokens_in: int, tokens_out: int,
                      tokens_cached: int) -> float:
    """Estimativa best-effort. Preços referência Sonnet 4.6 (jan 2026):
    $3 / M input, $15 / M output, $0.30 / M cache hit."""
    rates = {
        "claude-sonnet-4-6": (3.0, 15.0, 0.30),
        "claude-opus-4-7": (15.0, 75.0, 1.50),
        "claude-haiku-4-5": (0.80, 4.0, 0.08),
    }
    in_rate, out_rate, cache_rate = rates.get(model, (3.0, 15.0, 0.30))
    return (
        tokens_in * in_rate / 1_000_000
        + tokens_out * out_rate / 1_000_000
        + tokens_cached * cache_rate / 1_000_000
    )


def invoke_agent(
    *,
    system_prompt: str,
    user_message: str,
    model: str = DEFAULT_MODEL,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    temperature: float = DEFAULT_TEMPERATURE,
    enable_caching: bool = True,
    fixture_id: str | None = None,
) -> EvalInvocation:
    """Invoca o agente conforme o modo resolvido por `_eval_mode()`.

    - claude-code-local → grava prompt em `.eval-runs/`; lê resposta se existir.
    - anthropic-sdk     → chama Anthropic SDK com prompt caching.
    - dry-run           → retorna stub, runner faz skip.
    """
    started = time.monotonic()
    mode = _eval_mode()

    if mode == "claude-code-local":
        return _claude_code_local_invoke(
            system_prompt=system_prompt,
            user_message=user_message,
            model=model,
            fixture_id=fixture_id,
        )

    if mode == "dry-run":
        return EvalInvocation(
            text="",
            model=model,
            latency_ms=(time.monotonic() - started) * 1000,
            tokens_in=0,
            tokens_out=0,
            dry_run=True,
            mode="dry-run",
        )

    # Importação preguiçosa: não requer anthropic instalado em dry-run.
    try:
        import anthropic  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "anthropic SDK ausente. Instale: pip install -r helpers/requirements-dev.txt"
        ) from exc

    client = anthropic.Anthropic()

    if enable_caching:
        system = [
            {
                "type": "text",
                "text": system_prompt,
                "cache_control": {"type": "ephemeral"},
            }
        ]
    else:
        system = system_prompt

    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system,
        messages=[{"role": "user", "content": user_message}],
    )

    text = ""
    for block in response.content:
        if getattr(block, "type", None) == "text":
            text += block.text

    usage = response.usage
    tokens_in = getattr(usage, "input_tokens", 0)
    tokens_out = getattr(usage, "output_tokens", 0)
    tokens_cached = getattr(usage, "cache_read_input_tokens", 0) or 0

    return EvalInvocation(
        text=text,
        model=model,
        latency_ms=(time.monotonic() - started) * 1000,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        tokens_cached=tokens_cached,
        cost_usd=_estimate_cost_usd(model, tokens_in, tokens_out, tokens_cached),
        raw_response=response.model_dump() if hasattr(response, "model_dump") else None,
    )
