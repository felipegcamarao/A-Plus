"""MB-J / passo 9.2 — hardening por-agente de #02-Threat e #03-Plan.

02: regra Override Completo por **≥2 fatores de risco** (pii/auth/db) + ameaça
    STRIDE-S de OAuth-callback (`redirect_uri` não-validado).
03: os snippets de código do prompt resolvem contra os **helpers REAIS** (a classe
    de bug `write_entry` ≠ `append_entry`, e `emit(...)` chamado com a API real —
    `HandoffSchema` posicional, não kwargs inexistentes). "Sweep empírico de
    superfície": todo símbolo importado nos snippets de 02/03 é importável de fato.
"""
from __future__ import annotations

import importlib
import re
from pathlib import Path

from helpers import prompt_lint as pl

# `from helpers.<mod> import a, b` OU `from schemas.<mod> import a, b` (linhas de snippet).
_IMPORT_RE = re.compile(
    r"from\s+((?:helpers|schemas)(?:\.\w+)+)\s+import\s+([^#;\n]+)"
)

# v6.2.0 (MB-8/Lote A, GO gate 4 2026-07-03/04): schema-bridges intra-orquestrador
# APOSENTADOS com uso zero medido (telemetria + grep) — descarte híbrido
# ADR-039/ADR-072 → History/schemas-orquestradores-v5/. Os prompts v5 ARQUIVADOS
# (texto congelado, ADR-072) ainda citam esses módulos em snippet; o sweep os
# reconhece como aposentados-com-snapshot em vez de exigir módulo vivo. FROZEN:
# este conjunto SÓ pode encolher (mesma disciplina dos baselines RS-TE-002);
# módulo novo aqui sem linha aprovada em tabela de gate 4 é violação.
_RETIRED_ARCHIVED_MODULES: frozenset[str] = frozenset({
    "schemas.plan_orchestrator_state",
    "schemas.threat_orchestrator_state",
    "schemas.sentinel_orchestrator_state",
})


def _agent_texts(prefix: str) -> dict[Path, str]:
    base = pl.agents_dir() / prefix
    return {p: p.read_text(encoding="utf-8") for p in sorted(base.glob("*.md"))}


def _imported_symbols(text: str) -> list[tuple[str, str]]:
    """Extrai (modulo, simbolo) de cada `from X import a, b` em snippets."""
    out: list[tuple[str, str]] = []
    for m in _IMPORT_RE.finditer(text):
        mod = m.group(1)
        for name in m.group(2).split(","):
            name = name.strip().split(" as ")[0].strip()
            if name and name.isidentifier():
                out.append((mod, name))
    return out


def test_mbj_02_03():
    # ── (A) SWEEP EMPÍRICO: todo símbolo importado nos snippets de 02 e 03 resolve
    #        contra o helper/schema REAL (pega write_entry≠append_entry, emit de
    #        módulo errado, schema renomeado, etc.).
    unresolved: list[str] = []
    swept = 0
    for prefix in ("02-threat", "03-plan"):
        for path, text in _agent_texts(prefix).items():
            for mod, name in _imported_symbols(text):
                swept += 1
                if mod in _RETIRED_ARCHIVED_MODULES:
                    # aposentado com snapshot em History/ (MB-8/Lote A) — o texto
                    # arquivado é congelado e não pode ser editado (ADR-072).
                    snapshot = (
                        pl.agents_dir().parent.parent
                        / "History" / "schemas-orquestradores-v5"
                        / (mod.rsplit(".", 1)[1] + ".py")
                    )
                    assert snapshot.is_file(), (
                        f"{path.name}: módulo aposentado {mod} SEM snapshot em "
                        f"History/schemas-orquestradores-v5/ (descarte híbrido violado)"
                    )
                    continue
                try:
                    module = importlib.import_module(mod)
                except ModuleNotFoundError:
                    unresolved.append(f"{path.name}: módulo inexistente {mod}")
                    continue
                if not hasattr(module, name):
                    unresolved.append(f"{path.name}: {mod} não expõe `{name}`")
    assert swept >= 5, f"sweep coletou poucos imports ({swept}) — regex provavelmente quebrada"
    assert not unresolved, "snippets referenciam símbolos inexistentes:\n  " + "\n  ".join(unresolved)

    # ── (B) 03-Plan: o handoff usa a API REAL de emit() (HandoffSchema posicional),
    #        não os kwargs inexistentes (`artifacts=`, emit(previous_agent=...)).
    plan = (pl.agents_dir() / "03-plan" / "03-Plan-Agent.md").read_text(encoding="utf-8")
    assert "HandoffSchema(" in plan, "03-Plan não constrói HandoffSchema antes de emit()"
    assert "emit(handoff" in plan, "03-Plan não chama emit() com o HandoffSchema posicional"
    assert "artifacts=[str(" not in plan, "03-Plan ainda usa o kwarg inexistente `artifacts=` em emit()"
    # os kwargs canônicos de emit() (que de fato existem na assinatura real)
    assert "gates_passed=set()" in plan and "project_path=" in plan

    # ── (C) 02-Threat: Override Completo por ≥2 fatores (não exige os 3 — insecure design)
    threat = (pl.agents_dir() / "02-threat" / "02-Threat-Agent.md").read_text(encoding="utf-8")
    assert re.search(r"pelo menos 2 dos 3", threat), "02-Threat não documenta a regra de ≥2 fatores"
    assert "AND (auth_externa ≠ none) AND (db_persistido ≠ none)" not in threat, (
        "02-Threat ainda usa a regra antiga de exigir os 3 fatores (AND/AND)"
    )

    # ── (D) 02a-stride: STRIDE-S cobre OAuth-callback / redirect_uri
    stride = (pl.agents_dir() / "02-threat" / "02a-stride.md").read_text(encoding="utf-8")
    assert re.search(r"OAuth-callback|redirect_uri", stride), (
        "02a-stride não enumera a ameaça STRIDE-S de OAuth-callback/redirect_uri"
    )


def test_mbj_02_03_no_new_over_cap():
    """As edições 9.2 NÃO introduzem novo over-cap ADR-027 (02a-stride/03-plan sob cap)."""
    over = pl.over_cap_ids()
    assert "02a-stride" not in over, "02a-stride passou do cap 5120B após a edição STRIDE-S"
    assert "03-plan" not in over, "03-plan (orquestrador decomposto) passou de 200 linhas"
