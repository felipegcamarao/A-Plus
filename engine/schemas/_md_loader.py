"""
Loader híbrido `.md` + YAML frontmatter para os schemas Pydantic do workspace.

Cada artefato da Pipeline A+ é um arquivo `.md` cujo frontmatter YAML é o
"objeto JSON" estruturado validável; o corpo Markdown é texto opaco.
Este módulo separa os dois e valida apenas o frontmatter contra o schema.

RS-008 (write-time quarantine): o corpo Markdown NÃO é interpretado como
instrução — só o frontmatter passa pelo schema. Ataques de injection no
corpo são tratados pelo `memory_writer.validate_content()` (regex pipeline),
não por este loader.
"""
from __future__ import annotations

from pathlib import Path

import frontmatter

from ._base import StrictModel


def load_md_with_frontmatter(path: Path) -> tuple[dict, str]:
    """Lê arquivo `.md`, retorna `(frontmatter_dict, body_str)`.

    Raises:
        FileNotFoundError: se o path não existir.
        ValueError: se o YAML frontmatter for malformado.
    """
    if not isinstance(path, Path):
        path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo .md não encontrado: {path}")
    try:
        post = frontmatter.load(str(path), encoding="utf-8")
    except Exception as exc:
        raise ValueError(f"YAML frontmatter malformado em {path}: {exc}") from exc
    return dict(post.metadata), post.content


def save_md_with_frontmatter(
    path: Path,
    frontmatter_data: dict,
    body: str,
) -> None:
    """Escreve `path` com YAML frontmatter + corpo Markdown.

    Atômico via `Path.write_text` (sobrescreve). UTF-8 explícito.
    """
    if not isinstance(path, Path):
        path = Path(path)
    post = frontmatter.Post(body, **frontmatter_data)
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = frontmatter.dumps(post)
    path.write_text(rendered, encoding="utf-8")


def validate_md_against_schema(
    path: Path,
    schema_cls: type[StrictModel],
) -> StrictModel:
    """Lê `.md`, valida frontmatter contra `schema_cls`, retorna instância validada.

    Em caso de erro de validação, a exceção `ValidationError` do Pydantic
    é propagada — o caller pode capturar e formatar com o path do arquivo
    para mensagem útil ao usuário.

    Raises:
        FileNotFoundError | ValueError | pydantic.ValidationError
    """
    fm, _body = load_md_with_frontmatter(path)
    return schema_cls.model_validate(fm)
