"""conftest.py — bootstrap de sys.path da suíte de schemas (v5.0.0 / MB-03).

`tests/schemas/` foi promovida a top-level (MB-03), unificando as antigas
`engine/schemas/tests` e `tests/schemas`. Este conftest garante que `engine/`
(pacotes `schemas/` e `helpers/`) e `engine/helpers` (imports bare) estejam em
`sys.path`, resolvendo `from schemas.<mod> import ...` para TODOS os arquivos —
tanto os que antes dependiam da inserção implícita por rootdir quanto os que se
auto-injetavam. Resolução via _paths (SSOT R-07); nunca path absoluto.

Layout: tests/schemas -> tests -> A+ AGENTS -> engine.
"""
import sys
from pathlib import Path

_ENGINE = Path(__file__).resolve().parents[2] / "engine"
# Anchor de bootstrap relativo a __file__. engine/ -> `from schemas.<mod> import`
# (schemas = engine/schemas); engine/helpers -> imports bare de helpers, se houver.
for _p in (str(_ENGINE), str(_ENGINE / "helpers")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
