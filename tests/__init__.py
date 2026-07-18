"""Suíte de testes unificada da Pipeline A+ (top-level — v5.0.0 / ADR-034 / MB-03).

Subpacotes: `tests.agents`, `tests.schemas`, `tests.helpers`. Este `__init__.py`
é OBRIGATÓRIO: sem ele, o pytest (import-mode=prepend) trataria `tests/schemas`
e `tests/helpers` como pacotes top-level `schemas`/`helpers`, inserindo `tests/`
em sys.path e sombreando os pacotes reais `engine/schemas` e `engine/helpers`.
Com este marcador, os módulos de teste são `tests.<sub>.<mod>` e os imports
`from schemas.* import` / `from helpers.* import` resolvem para engine/ (R-01).
"""
