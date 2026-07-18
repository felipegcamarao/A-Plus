"""
helpers/_context_loader.py — Camada de UX em PT-BR sobre ContextSchema (ADR-008).

Os agentes Pipeline (#00..#10) consomem o passaporte canônico via este loader
em vez de chamar `ContextSchema.load()` diretamente. Erros do Pydantic são
re-empacotados em mensagens descritivas com instrução de remediação.

Migração:
- v3.x — `context.md` (alias legado) aceito com warning
- v4.0.0 — BREAKING: apenas `context-[slug].md` (canônico) é aceito.
  (O script `migrate_v3_to_v4.py` foi APOSENTADO no MB-8 v6.2.0 — 0 projeto
  v3.x restante; migração manual: renomear + frontmatter. Snapshot em
  `History/helpers-aposentados-v620/`.)

Importação:
    from _context_loader import load_context, save_context, ContextNotFoundError
"""
from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# Acesso à pasta schemas/ — adicionada ao sys.path para evitar dependência
# de package install. Mantém compat com modo "rodar sem setup" (R-02).
_SCHEMAS_DIR = Path(__file__).resolve().parent.parent / "schemas"
if str(_SCHEMAS_DIR.parent) not in sys.path:
    sys.path.insert(0, str(_SCHEMAS_DIR.parent))

from schemas._md_loader import load_md_with_frontmatter, save_md_with_frontmatter  # noqa: E402
from schemas.context_schema import ContextSchema  # noqa: E402
from schemas.implementation_log_schema import ImplementationLogSchema  # noqa: E402


class ContextNotFoundError(FileNotFoundError):
    """Passaporte (context-[slug].md ou context.md) não encontrado."""


class ContextValidationError(ValueError):
    """Passaporte encontrado mas não passa em ContextSchema."""


def load_context(project_path: Path, slug: str | None = None) -> ContextSchema:
    """Resolve passaporte canônico e valida. Mensagens em PT-BR para agentes.

    v4.0.0 BREAKING (ADR-008): `slug` tornou-se obrigatório. Alias `context.md`
    removido. Migração manual de projetos pré-v4.0.0: renomear para
    `context-<slug>.md` + `slug`/`schema_version` no frontmatter.

    Args:
        project_path: pasta raiz do projeto.
        slug: slug canônico (OBRIGATÓRIO em v4.0.0).

    Returns:
        Instância validada de `ContextSchema`.

    Raises:
        ContextNotFoundError: se `context-[slug].md` não existir (com instrução
            de migração se `context.md` legacy for detectado).
        ContextValidationError: se o frontmatter for inválido.
        ValueError: se `slug` ausente.
    """
    project_path = Path(project_path)
    if slug is None:
        raise ValueError(
            "load_context v4.0.0 (BREAKING): parâmetro `slug` tornou-se "
            "obrigatório. Use o slug canônico do projeto."
        )
    try:
        return ContextSchema.load(project_path, slug=slug)
    except FileNotFoundError as exc:
        raise ContextNotFoundError(str(exc)) from exc
    except Exception as exc:  # ValidationError do Pydantic
        raise ContextValidationError(
            f"❌ Passaporte encontrado mas inválido contra ContextSchema.\n"
            f"   Pasta: {project_path}\n"
            f"   Slug:  {slug}\n"
            f"   Detalhe Pydantic:\n{exc}"
        ) from exc


def save_context(ctx: ContextSchema, project_path: Path) -> Path:
    """Salva ctx em `project_path/context-[ctx.slug].md` (sempre canônico).

    Reusa o body Markdown existente se o arquivo já existir; senão, body vazio.
    """
    project_path = Path(project_path)
    target = project_path / f"context-{ctx.slug}.md"
    body = ""
    if target.exists():
        _, body = load_md_with_frontmatter(target)
    fm = ctx.model_dump(mode="json")
    save_md_with_frontmatter(target, fm, body)
    return target


# --------- Gate inter-bloco (Block 3 Passo 3.4 — GAP-NEW-021) ---------

def is_block_complete(
    project_path: Path,
    slug: str,
    block_order: int,
) -> bool:
    """Verifica se o Milestone Block N foi concluído no implementation-log.

    Usado pelo `04-Executor-Agent` antes de iniciar o bloco N+1 (resolve
    GAP-NEW-021 — gate automático "Bloco N+1 só inicia após N marcado ✅").

    Critério: o log carrega via `ImplementationLogSchema` e a chave
    `str(block_order)` existe em `log.blocos` com pelo menos 1 passo, e
    **todos** os passos têm `status == "concluido"`.

    Args:
        project_path: pasta raiz do projeto.
        slug: slug canônico do projeto (`pipeline-a-plus-evolucao` etc.).
        block_order: ordem do bloco a verificar (1-indexed; corresponde ao
            `ordem_execucao` do `MilestoneBlockRef` no `00-INDEX.md`).

    Returns:
        True se todos os passos do bloco N têm `status == "concluido"` E
        existe pelo menos 1 passo registrado para o bloco. False em qualquer
        outra situação (log ausente, parse falha, bloco vazio, passo
        em_andamento/bloqueado/skip/pendente).

    NOTA DE COMPATIBILIDADE: a função NÃO levanta exceções — sempre retorna
    bool. Caller (#04) é quem decide bloquear ou não. Comportamento
    idempotente; sem side effects. Frontmatter narrativo (sem YAML schema-
    compatível) → False, modo seguro.
    """
    project_path = Path(project_path)
    log_path = project_path / f"implementation-log-{slug}.md"
    if not log_path.exists():
        return False

    try:
        frontmatter, _body = load_md_with_frontmatter(log_path)
        log = ImplementationLogSchema.model_validate(frontmatter)
    except Exception:
        return False

    block_key = str(block_order)
    passos = log.blocos.get(block_key, [])
    if not passos:
        return False
    return all(p.status == "concluido" for p in passos)
