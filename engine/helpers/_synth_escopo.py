"""_synth_escopo — Sintetiza escopo-[slug].md a partir de context-[slug].md.

Usado APENAS pelo #00-Brief-Agent em modo Fast-Track (ADR-025), quando o
#01-Brainstorm-Agent é pulado. Gera um escopo mínimo viável que satisfaz
EscopoSchema.model_validate(), marcando is_synthetic no corpo do markdown
para que agentes downstream (#03-Plan principalmente) saibam que o escopo
não veio de deep-dive humano.

Polish-driven divergence vs PLANO-IMPL-handoff-confirmacao-v4.2.1 §7.1:
  - O plano propunha frontmatter rico com is_synthetic/synth_source/
    visao_geral/publico_alvo/mvp_top_5/stack_proposta/fora_do_escopo dentro
    do frontmatter. EscopoSchema atual tem extra="forbid" e NÃO aceita
    esses campos. Solução adotada (zero schema change, R-01):
      • Frontmatter = estritamente EscopoSchema-compatível
        (slug, nome_projeto, tamanho_classificado, mvp[], funcionalidades_completas[],
         perguntas_pendentes, decisoes_aprovadas, created_at).
      • Corpo do markdown contém marcadores synth visíveis
        ("is_synthetic: true", synth_source, synth_timestamp) + texto rico
        com visão geral, público-alvo, MVP top-5, stack, fora-do-escopo.
      • Esse layout preserva R-01 (sem schema change), R-08 (extra=forbid
        intacto) e satisfaz os 4 testes (3 testes inspecionam o corpo,
        1 testa que o frontmatter passa EscopoSchema.model_validate).

Restrições:
  - NÃO chama LLM (puro Python determinístico).
  - NÃO faz pesquisa web.
  - Apenas reorganiza campos do context.md no formato EscopoSchema.

ADR canônico: ADR-025 (Modo Fast-Track no #00-Brief-Agent).
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

# schemas/ é módulo irmão do helpers/ — adicionar ao path se ainda não estiver.
import sys
_SCHEMAS_PARENT = Path(__file__).resolve().parent.parent
if str(_SCHEMAS_PARENT) not in sys.path:
    sys.path.insert(0, str(_SCHEMAS_PARENT))

from schemas.escopo_schema import EscopoSchema, FuncionalidadeEntry  # noqa: E402

__all__ = ["synthesize_from_context"]


def synthesize_from_context(
    context_path: Path,
    output_dir: Path,
) -> Path:
    """Gera escopo-[slug].md sintético a partir de context-[slug].md.

    Args:
        context_path: Caminho absoluto do context-[slug].md já salvo
            pelo #00-Brief-Agent.
        output_dir: Pasta de saída (raiz do projeto).

    Returns:
        Path do escopo-[slug].md gerado.

    Raises:
        ValueError: context.md sem frontmatter parseável ou sem `slug`.
        FileExistsError: escopo-[slug].md já existe (não sobrescreve).
        pydantic.ValidationError: EscopoSchema rejeita o frontmatter
            sintetizado (defesa em profundidade).
    """
    context_path = Path(context_path)
    output_dir = Path(output_dir)

    passport = _read_context_frontmatter(context_path)

    slug = passport.get("slug")
    if not slug:
        raise ValueError(
            f"context.md em {context_path} não tem campo 'slug' no frontmatter"
        )

    escopo_path = output_dir / f"escopo-{slug}.md"
    if escopo_path.exists():
        raise FileExistsError(
            f"{escopo_path} já existe — não sobrescreve (operação idempotente)"
        )

    # Construir frontmatter estritamente EscopoSchema-compatible
    mvp_features = _infer_mvp_from_metricas(
        passport.get("metricas_sucesso") or [],
    )
    mvp_slugs = [_slugify(f["titulo"])[:60] for f in mvp_features]
    mvp_slugs = [s for s in mvp_slugs if 3 <= len(s) <= 60]

    funcionalidades = [
        FuncionalidadeEntry(
            nome=f["titulo"][:120],
            prioridade=f["prioridade"],
            descricao=f["descricao"],
        )
        for f in mvp_features
    ]

    tamanho = _classify_size(len(mvp_features))

    created_at = datetime.now(timezone.utc)
    nome_projeto = (
        passport.get("nome_projeto") or passport.get("projeto") or "Projeto sintético"
    )

    escopo_obj = EscopoSchema(
        slug=slug,
        nome_projeto=nome_projeto[:100],
        mvp=mvp_slugs,
        funcionalidades_completas=funcionalidades,
        tamanho_classificado=tamanho,
        perguntas_pendentes=[],
        decisoes_aprovadas=[
            "synthetic-mode-fast-track-adr-025",
            f"synth-from-context-{slug}",
        ],
        created_at=created_at,
    )

    # Defesa em profundidade — re-valida via model_validate(dict)
    EscopoSchema.model_validate(escopo_obj.model_dump(mode="json"))

    md = _render_synthetic_escopo(
        escopo_obj,
        passport=passport,
        synth_timestamp=created_at,
        mvp_features=mvp_features,
    )
    escopo_path.write_text(md, encoding="utf-8")

    return escopo_path


# ─────────────────────────────────────────────────────────────────────
# Helpers internos
# ─────────────────────────────────────────────────────────────────────


def _read_context_frontmatter(context_path: Path) -> dict[str, Any]:
    """Lê o frontmatter YAML do context.md (entre `---` no topo)."""
    text = context_path.read_text(encoding="utf-8")
    parts = text.split("---")
    if len(parts) < 3:
        raise ValueError(
            f"context.md em {context_path} sem frontmatter YAML delimitado por '---'"
        )
    passport = yaml.safe_load(parts[1]) or {}
    if not isinstance(passport, dict):
        raise ValueError(
            f"frontmatter de {context_path} não é um mapeamento YAML"
        )
    return passport


def _infer_mvp_from_metricas(metricas: list[Any]) -> list[dict[str, Any]]:
    """Heurística mínima: cada métrica de sucesso vira 1 feature MVP.

    Limitação conhecida: deriva apenas título a partir da string da métrica.
    Profundidade real só com deep-dive humano (modo Completo).
    """
    mvp: list[dict[str, Any]] = []
    for i, m in enumerate(list(metricas)[:5], start=1):
        titulo = str(m).strip()
        if not titulo:
            continue
        mvp.append(
            {
                "id": f"F{i:02d}",
                "titulo": titulo,
                "descricao": (
                    f"Funcionalidade inferida automaticamente da métrica "
                    f"de sucesso: {titulo}. Profundidade limitada — escopo "
                    f"sintético gerado em modo Fast-Track (ADR-025)."
                ),
                "prioridade": "P0" if i <= 3 else "P1",
            }
        )
    return mvp


def _classify_size(n_features: int) -> str:
    """Tamanho do projeto baseado em contagem de features MVP."""
    if n_features <= 2:
        return "SMALL"
    if n_features <= 4:
        return "MEDIUM"
    return "LARGE"


def _slugify(text: str) -> str:
    """Slug canônico ADR-008: minúsculas, dígitos, hífen apenas."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFD", text)
    no_diacritics = "".join(
        c for c in normalized if unicodedata.category(c) != "Mn"
    )
    lowered = no_diacritics.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", lowered).strip("-")
    return slug


def _render_synthetic_escopo(
    escopo: EscopoSchema,
    *,
    passport: dict[str, Any],
    synth_timestamp: datetime,
    mvp_features: list[dict[str, Any]],
) -> str:
    """Renderiza markdown do escopo sintético: frontmatter (EscopoSchema)
    + corpo com marcadores synth + texto rico inferido do passaporte."""
    frontmatter_yaml = yaml.safe_dump(
        escopo.model_dump(mode="json"),
        allow_unicode=True,
        sort_keys=False,
    )

    visao_geral = (
        passport.get("objetivo_1_linha")
        or passport.get("descricao")
        or "Visão geral inferida do passaporte (modo Fast-Track)."
    )
    publico_alvo = passport.get("publico_alvo") or "a definir"
    tipo_projeto = passport.get("tipo_projeto") or "a definir"
    stack_proposta = passport.get("stack_obrigatoria") or []
    fora_do_escopo = passport.get("fora_do_escopo_mvp") or []

    mvp_lines = "\n".join(
        f"- **{f['id']} — {f['titulo']}** ({f['prioridade']}): {f['descricao']}"
        for f in mvp_features
    ) or "- (nenhuma métrica de sucesso encontrada no passaporte)"

    if isinstance(stack_proposta, list) and stack_proposta:
        stack_lines = "\n".join(f"- {s}" for s in stack_proposta)
    else:
        stack_lines = "- (stack não informada no passaporte)"

    fora_lines = "\n".join(f"- {x}" for x in fora_do_escopo) or "- (nenhum item)"

    return f"""---
{frontmatter_yaml}---

# Escopo — {escopo.nome_projeto} (SINTÉTICO — modo Fast-Track)

> ⚠️ **Documento sintético gerado pelo #00-Brief-Agent em modo Fast-Track
> (ADR-025).** Este escopo NÃO passou pelo ciclo Q&A do #01-Brainstorm-Agent.
> Profundidade é mínima — apenas o suficiente para satisfazer EscopoSchema
> e desbloquear agentes downstream (#02, #03). Para deep-dive humano,
> execute #01-Brainstorm-Agent manualmente em sessão separada e substitua
> este arquivo.

## Metadata de Síntese (ADR-025)

```yaml
is_synthetic: true
synth_source: context.md
synth_timestamp: {synth_timestamp.isoformat()}
tipo_projeto: {tipo_projeto}
```

## Visão Geral
{visao_geral}

## Público-Alvo
{publico_alvo}

## MVP — Top 5 Funcionalidades (inferidas)
{mvp_lines}

## Stack Proposta
{stack_lines}

## Fora do Escopo
{fora_lines}

---
*Gerado por: helpers/_synth_escopo.py | Pipeline A+ v4.2.1 | ADR-025*
"""
