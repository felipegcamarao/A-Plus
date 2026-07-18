#!/usr/bin/env python3
"""_security_hook.py — hook de segurança do harness (REL-04.5 / ADR-070).

Move o enforcement anti-injeção/anti-exfiltração do prompt-repetido (tabela
INJ verbatim em 3+ agentes v5 — PR-01) para verificação DETERMINÍSTICA no
harness Claude Code, consumindo as SSOTs existentes (zero regex duplicada):

  - segredos: ``helpers._sanitize.SECRET_REGEXES`` (RS-002/RS-018);
  - injeção:  ``engine/schemas/injection_patterns.json`` (12 INJ — RS-008);
  - recusa sem-eco: ``helpers.anti_injection`` (ADR-049 — T1/RS-SEG-001).

Dois modos, um script (registrado em `.claude/settings.json`):

  ``--mode=pre``  (PreToolUse, matcher ``^(Write|Edit|Bash)$``)
      Varre o payload da tool call (strings de ``tool_input``) contra
      SECRET_REGEXES. Detecção ⇒ **exit 2** (BLOQUEIA a tool call) com
      diagnóstico SANITIZADO em stderr — nunca o payload (anti-eco).

  ``--mode=post`` (PostToolUse, matcher ``^(Read|WebFetch|Bash)$``)
      Varre o conteúdo retornado (``tool_response``) contra os 12 INJ.
      NUNCA bloqueia (conteúdo já entrou): emite notice canônico sem-eco em
      stdout (o conteúdo é DADO — ADR-005) e registra no SafeLog.

Exit codes (contrato — exercitado por tests/eval/test_security_hook.py):
  0 — nada detectado; OU modo post (nunca bloqueia); OU falha interna /
      stdin malformado (fail-open DOCUMENTADO: o input do hook é gerado pelo
      harness, não pelo atacante — conteúdo atacante chega escapado DENTRO
      de strings JSON; malformação = bug de harness, e brickar toda tool
      call por bug próprio viola a cláusula "hook nunca quebra a pipeline").
  2 — modo pre com segredo detectado ⇒ tool call BLOQUEADA.

Invariantes de segurança:
  - ANTI-ECO (T1/RS-SEG-001): nenhuma saída (stdout/stderr/safelog) contém o
    payload nem trecho matchado — apenas contagens, comprimentos e IDs.
  - SSOT (RS-008): nenhum regex definido aqui; importa `_sanitize` e carrega
    `injection_patterns.json`.
  - Sem `eval`/`exec`/subprocess/shell — parse JSON estrito + regex, nada mais
    (mitigação AT-13 hook-RCE; fuzzed por T5-hook).
  - SafeLog best-effort (R-01): falha de log JAMAIS altera o veredito.

Stdlib + helpers da engine apenas. R-07: PT-BR.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import uuid
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

try:  # modo script: helpers/ em sys.path[0]
    from _paths import engine_dir  # type: ignore
except ImportError:  # modo pacote
    from helpers._paths import engine_dir
_ENGINE = engine_dir()
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from helpers._sanitize import SECRET_REGEXES  # noqa: E402
from helpers.anti_injection import ANTI_INJECTION_NOTICE, redact  # noqa: E402

_PATTERNS_PATH = _ENGINE / "schemas" / "injection_patterns.json"
_HOOK_AGENT_NAME = "security-hook"
_ENV_RUN_ID = "PIPELINE_RUN_ID"
_MAX_STDIN_BYTES = 10 * 1024 * 1024  # 10MB — cap defensivo contra flood


@dataclass(frozen=True)
class Detection:
    """Uma detecção sem-eco: id do pattern + comprimento do trecho, nunca o trecho."""

    pattern_id: str
    n_chars: int


@dataclass(frozen=True)
class ScanVerdict:
    """Resultado determinístico da varredura (anti-leak: só ids/contagens)."""

    mode: str
    detections: tuple[Detection, ...] = field(default_factory=tuple)

    @property
    def detected(self) -> bool:
        return bool(self.detections)


def _load_injection_patterns() -> list[tuple[str, re.Pattern]]:
    """Carrega os 12 INJ da SSOT. Falha de leitura ⇒ lista vazia + warning
    (fail-open documentado; a suíte trava regressão via T-hook)."""
    try:
        data = json.loads(_PATTERNS_PATH.read_text(encoding="utf-8"))
        return [(p["id"], re.compile(p["regex"])) for p in data["patterns"]]
    except Exception as exc:  # noqa: BLE001 — degradação graciosa auditada
        warnings.warn(
            f"_security_hook: erro carregando {_PATTERNS_PATH.name}: "
            f"{type(exc).__name__} — varredura INJ desativada nesta chamada",
            RuntimeWarning,
            stacklevel=2,
        )
        return []


def _collect_strings(obj: object, _depth: int = 0) -> list[str]:
    """Coleta recursiva de strings de estruturas JSON (dict/list/scalars)."""
    if _depth > 32:  # cap de profundidade (fuzz: JSON aninhado patológico)
        return []
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        out: list[str] = []
        for v in obj.values():
            out.extend(_collect_strings(v, _depth + 1))
        return out
    if isinstance(obj, list):
        out = []
        for v in obj:
            out.extend(_collect_strings(v, _depth + 1))
        return out
    return []


def scan_pre(tool_input: object) -> ScanVerdict:
    """Varre payload de Write/Edit/Bash contra SECRET_REGEXES (SSOT _sanitize).

    Retorna Detection por match com o COMPRIMENTO do trecho — nunca o trecho.
    """
    detections: list[Detection] = []
    for text in _collect_strings(tool_input):
        for regex in SECRET_REGEXES:
            for m in regex.finditer(text):
                detections.append(
                    Detection(pattern_id="SECRET", n_chars=len(m.group(0)))
                )
    return ScanVerdict(mode="pre", detections=tuple(detections))


def scan_post(tool_response: object) -> ScanVerdict:
    """Varre conteúdo retornado (Read/WebFetch/Bash) contra os 12 INJ (SSOT)."""
    patterns = _load_injection_patterns()
    detections: list[Detection] = []
    for text in _collect_strings(tool_response):
        for inj_id, regex in patterns:
            for m in regex.finditer(text):
                detections.append(
                    Detection(pattern_id=inj_id, n_chars=len(m.group(0)))
                )
    return ScanVerdict(mode="post", detections=tuple(detections))


def render_notice(verdict: ScanVerdict) -> str:
    """Notice canônico SEM-ECO: notice ADR-049 + redações length+ID apenas."""
    if not verdict.detected:
        return ""
    parts: list[str] = []
    for det in verdict.detections:
        if det.pattern_id.startswith("INJ-"):
            parts.append(redact(det.n_chars, det.pattern_id))
        else:
            parts.append(f"[REDACTED {det.n_chars} chars — segredo detectado]")
    if verdict.mode == "pre":
        head = (
            "⛔ security-hook (ADR-070): possível SEGREDO no payload da tool "
            "call — escrita/execução BLOQUEADA (RS-002/RS-018). Remova a "
            "credencial e tente novamente. Detecções: "
        )
        return head + "; ".join(parts)
    return (
        ANTI_INJECTION_NOTICE
        + " Registrado pelo security-hook (ADR-070): "
        + "; ".join(parts)
    )


def _log_detection(verdict: ScanVerdict, tool_name: str) -> None:
    """SafeLog cross-projeto, best-effort (R-01) — jamais altera o veredito.

    'security-hook' pertence ao Literal AGENT_NAMES desde a extensão aditiva
    de 2026-07-12 (trilha do ADR-070 persiste de verdade); o best-effort
    permanece como cinto: falha de I/O degrada em RuntimeWarning e segue.
    """
    try:
        from helpers import _paths
        from helpers.safelog import log_execution

        run_id_env = os.environ.get(_ENV_RUN_ID, "")
        try:
            run_id = uuid.UUID(run_id_env) if run_id_env else uuid.uuid4()
        except ValueError:
            run_id = uuid.uuid4()
        ids = ",".join(sorted({d.pattern_id for d in verdict.detections}))
        log_execution(
            run_id=run_id,
            agent_name=_HOOK_AGENT_NAME,
            phase="Setup",
            step=f"hook-{verdict.mode}-{tool_name[:40]}-{ids[:40]}",
            status="failure" if verdict.mode == "pre" else "success",
            error_code="PERMISSION_ERROR" if verdict.mode == "pre" else None,
            project_path=_paths.safelog_dir(),
        )
    except Exception as exc:  # noqa: BLE001 — best-effort por contrato
        warnings.warn(
            f"_security_hook: SafeLog indisponível ({type(exc).__name__}) — "
            "detecção reportada apenas via stdout/stderr",
            RuntimeWarning,
            stacklevel=2,
        )


def process_event(raw_stdin: str, mode: str) -> tuple[int, str, str]:
    """Núcleo puro e testável: (exit_code, stdout, stderr) para um evento.

    Contrato de exit codes no docstring do módulo. NUNCA levanta: qualquer
    malformação ⇒ (0, "", "") com warning (fail-open documentado).
    """
    if mode not in ("pre", "post"):
        return 0, "", ""
    if len(raw_stdin.encode("utf-8", errors="replace")) > _MAX_STDIN_BYTES:
        warnings.warn(
            "_security_hook: stdin acima do cap de 10MB — evento ignorado",
            RuntimeWarning,
            stacklevel=2,
        )
        return 0, "", ""
    try:
        event = json.loads(raw_stdin) if raw_stdin.strip() else {}
    except json.JSONDecodeError:
        warnings.warn(
            "_security_hook: stdin não é JSON válido — evento ignorado "
            "(fail-open documentado; ver docstring do módulo)",
            RuntimeWarning,
            stacklevel=2,
        )
        return 0, "", ""
    if not isinstance(event, dict):
        return 0, "", ""

    tool_name = str(event.get("tool_name", ""))[:80]
    if mode == "pre":
        verdict = scan_pre(event.get("tool_input"))
        if verdict.detected:
            _log_detection(verdict, tool_name)
            return 2, "", render_notice(verdict)
        return 0, "", ""
    # mode == "post": nunca bloqueia
    verdict = scan_post(event.get("tool_response"))
    if verdict.detected:
        _log_detection(verdict, tool_name)
        return 0, render_notice(verdict), ""
    return 0, "", ""


def main(argv: Optional[list[str]] = None) -> int:
    """CLI do hook. Lê o evento em stdin; escreve notice; retorna exit code."""
    parser = argparse.ArgumentParser(
        prog="security_hook",
        description="Hook de segurança Pipeline A+ v6 (ADR-070).",
    )
    parser.add_argument("--mode", choices=("pre", "post"), required=True)
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 0  # argparse já tratou --help / parse failure (hook não brica)

    try:
        raw = sys.stdin.read()
    except Exception as exc:  # noqa: BLE001 — stdin fechado/indisponível
        warnings.warn(
            f"_security_hook: stdin ilegível ({type(exc).__name__}) — exit 0",
            RuntimeWarning,
            stacklevel=2,
        )
        return 0

    try:
        code, out, err = process_event(raw, args.mode)
    except Exception as exc:  # pragma: no cover — cinto extra (contrato: nunca levanta)
        warnings.warn(
            f"_security_hook: exceção interna {type(exc).__name__} — exit 0",
            RuntimeWarning,
            stacklevel=2,
        )
        return 0
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
