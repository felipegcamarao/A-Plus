"""scoring.py — Constantes executáveis de SCORING do workspace (Pipeline A+ v6.2.0).

Lar VIVO de `PESOS_DIM_27_CANONICOS` após a aposentadoria do schema-bridge
`schemas/sentinel_orchestrator_state.py` (MB-8/Lote A do ciclo engine-v620,
GO do gate 4 em 2026-07-03/04; descarte híbrido ADR-039/ADR-072 → snapshot em
`History/schemas-orquestradores-v5/`). A constante NÃO podia sair com o schema:
o gate de lockstep doc↔código da SSOT `docs/scoring-engine.md`
(`tests/test_scoring_lockstep.py`, RS-PA-013) tem consumo vivo real.

NORMATIVO:
- A SSOT das FÓRMULAS e PESOS é `docs/scoring-engine.md` (seção Dim 2.7); este
  módulo é o ESPELHO executável que o lockstep compara — divergência doc↔código
  põe a suíte vermelha (controle negativo incluso no gate).
- NÃO alterar os pesos aqui sem alterar a SSOT no MESMO commit (RS-PA-013:
  pesos canônicos literais do Sentinel v1.0.3; aceite do operador 2026-05-28).
- SELF-CONTAINED (K-03): stdlib-only, zero I/O/env/cwd — validação estrutural
  roda NO IMPORT (falha alto e cedo, nunca silenciosamente; padrão ADR-075).
"""
from __future__ import annotations

import re as _re

#: Pesos canônicos das 6 subdimensões Dim 2.7 do Sentinel v1.0.3 (RS-PA-013).
#: Fonte canônica: docs/scoring-engine.md. NÃO alterar fora de lockstep.
PESOS_DIM_27_CANONICOS: dict[str, float] = {
    "2.7.1": 0.20,  # Prompt Engineering Quality
    "2.7.2": 0.15,  # Output Validation Pipeline
    "2.7.3": 0.15,  # Agent Memory Architecture
    "2.7.4": 0.20,  # Meta-Harness Compliance
    "2.7.5": 0.15,  # Agentic Risk Profile (OWASP Agentic)
    "2.7.6": 0.15,  # LLM Observability
}

_SUBDIM_ID_RE = _re.compile(r"^2\.7\.\d$")


def _validate() -> None:
    """Valida a ESTRUTURA dos pesos no import (soma 1.00 + ids canônicos)."""
    if not PESOS_DIM_27_CANONICOS:
        raise ValueError("scoring: PESOS_DIM_27_CANONICOS vazio")
    for subdim, peso in PESOS_DIM_27_CANONICOS.items():
        if not _SUBDIM_ID_RE.match(subdim):
            raise ValueError(
                f"scoring: id de subdimensão inválido: {subdim!r} "
                f"(esperado regex {_SUBDIM_ID_RE.pattern})"
            )
        if not (0.0 < peso < 1.0):
            raise ValueError(f"scoring: peso fora de (0,1) em {subdim!r}: {peso!r}")
    soma = sum(PESOS_DIM_27_CANONICOS.values())
    if abs(soma - 1.0) > 1e-9:
        raise ValueError(f"scoring: soma dos pesos Dim 2.7 != 1.00: {soma!r}")


_validate()
