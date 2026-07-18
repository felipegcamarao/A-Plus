"""test_docs_generator_mb5.py — decisão REL-04.7j executável (MB-5/PR-26).

Decisão registrada (skill `docs` + docstring do `_docs_generator`): MANTER
`str.replace` (R-02, stdlib) em vez de template engine. A fragilidade aceita —
placeholder renomeado quebra SILENCIOSAMENTE (sai `{{...}}` órfão) — é
mitigada AQUI por guard executável:

  (a) lockstep template ↔ registro: todo `{{...}}` dos templates precisa estar
      em `KNOWN_PLACEHOLDERS` (placeholder novo sem registro = vermelho);
  (b) zero `{{...}}` órfão em QUALQUER saída gerada (README/CHANGELOG/
      release-notes/diagramas), incluindo o fluxo composto `build_docs_report`.

Fixtures em tmp_path (RS-TE-007); RS-PA-010 (guard ADRs read-only) intocado.
"""
from __future__ import annotations

import re

from helpers import _docs_generator as dg

_PLACEHOLDER_RE = re.compile(r"\{\{([a-zA-Z0-9_]+)\}\}")


def _placeholders(text: str) -> set[str]:
    return set(_PLACEHOLDER_RE.findall(text))


class TestPlaceholderLockstep:
    """(a) template ↔ KNOWN_PLACEHOLDERS em lockstep."""

    def test_templates_so_usam_placeholders_registrados(self):
        usados: set[str] = set()
        usados |= _placeholders(dg.README_TEMPLATE_PTBR)
        usados |= _placeholders(dg.CHANGELOG_TEMPLATE)
        for tpl in dg.MERMAID_TEMPLATES.values():
            usados |= _placeholders(tpl)
        nao_registrados = usados - dg.KNOWN_PLACEHOLDERS
        assert not nao_registrados, (
            "REL-04.7j: placeholder de template FORA do registro "
            f"KNOWN_PLACEHOLDERS (renomeou sem atualizar?): {nao_registrados}"
        )

    def test_registro_sem_orfaos_mortos(self):
        """Sanidade inversa: todo placeholder registrado é usado por algum
        template (registro não acumula entradas mortas)."""
        usados: set[str] = set()
        usados |= _placeholders(dg.README_TEMPLATE_PTBR)
        usados |= _placeholders(dg.CHANGELOG_TEMPLATE)
        for tpl in dg.MERMAID_TEMPLATES.values():
            usados |= _placeholders(tpl)
        assert dg.KNOWN_PLACEHOLDERS == usados


class TestSaidaSemPlaceholderOrfao:
    """(b) nenhuma saída gerada carrega `{{...}}` — a quebra silenciosa do
    str.replace fica IMPOSSÍVEL de passar despercebida pela suíte."""

    def test_readme_changelog_mermaid_sem_orfaos(self):
        readme = dg.generate_readme("proj-mb5", "6.2.0", "Descricao curta.")
        changelog = dg.generate_changelog(
            "proj-mb5", "6.2.0", changes={"Added": ["item novo"]})
        assert not _placeholders(readme)
        assert not _placeholders(changelog)
        for tipo in dg.MERMAID_TEMPLATES:
            assert not _placeholders(
                dg.generate_mermaid_diagram(tipo, "proj-mb5"))

    def test_build_docs_report_arquivos_gerados_sem_orfaos(self, tmp_path):
        dg.build_docs_report(
            "proj-mb5", "6.2.0", "Descricao do projeto de teste.",
            tmp_path / "saida")
        gerados = list((tmp_path / "saida").rglob("*.md")) + list(
            (tmp_path / "saida").rglob("*.mmd"))
        assert gerados, "build_docs_report não gerou artefatos"
        for p in gerados:
            orfaos = _placeholders(p.read_text(encoding="utf-8"))
            assert not orfaos, f"placeholder órfão em {p.name}: {orfaos}"
