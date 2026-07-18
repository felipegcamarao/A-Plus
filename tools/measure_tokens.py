"""measure_tokens.py — instrumento de medição de tokens de instrução por ciclo.

REL-04.8 (v6.0.0): compara o custo de instrução da pipeline ANTES (v5.x,
prompts em `agents/`) e DEPOIS (v6, subagents em `.claude/agents/` + skills),
com o MESMO instrumento e metodologia declarada:

    tokens(arquivo) = len(read_text(utf-8)) // 4

Heurística canônica herdada de `helpers._context_budget.ContextBudget
.estimate_read` (ADR-024; tokenizer exato fora de escopo). A medição é dirigida
por um MANIFEST versionado (`tools/token-manifests/*.json`) que lista, por
cenário e por fase, os arquivos de prompt efetivamente carregados naquela fase
— reprodutível por qualquer um:

    python tools/measure_tokens.py --manifest tools/token-manifests/v5.json
    python tools/measure_tokens.py --manifest ... --out docs/token-budget-x.md

Formato do manifest::

    {
      "version": "v5.6.0",
      "descricao": "...",
      "cenarios": {
        "nome": {
          "descricao": "...",
          "fases": {"00-brief": ["agents/00-brief/00-Brief-Agent.md", ...]}
        }
      }
    }

Regras de honestidade da medição:
- Arquivo listado no manifest que NÃO existe é ERRO (exit 2) — nunca conta 0
  silencioso (a ausência mascara regressão de medição).
- Saída determinística: mesma árvore + mesmo manifest ⇒ mesmo markdown
  byte-a-byte (sem timestamps).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]  # raiz do workspace A+ AGENTS
_ENGINE = _ROOT / "engine"
for _p in (str(_ENGINE),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from helpers._context_budget import ContextBudget  # noqa: E402

_MEASURE_AGENT = "measure-tokens"


def measure_manifest(manifest_path: Path, root: Path | None = None) -> dict:
    """Mede o manifest e retorna a estrutura de resultados.

    Retorno::

        {
          "version": str,
          "cenarios": {
            nome: {
              "descricao": str,
              "fases": {fase: {"arquivos": {rel_path: tokens}, "total": int}},
              "total": int,
            }
          }
        }

    Levanta ``FileNotFoundError`` se qualquer arquivo listado não existir
    (medição nunca conta 0 silencioso).
    """
    base = root if root is not None else _ROOT
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    budget = ContextBudget(agent_name=_MEASURE_AGENT)
    result: dict = {
        "version": manifest["version"],
        "descricao": manifest.get("descricao", ""),
        "nota": manifest.get("nota", ""),
        "cenarios": {},
    }
    for cen_name, cen in manifest["cenarios"].items():
        cen_out: dict = {"descricao": cen.get("descricao", ""), "fases": {}, "total": 0}
        for fase, arquivos in cen["fases"].items():
            fase_out: dict = {"arquivos": {}, "total": 0}
            for rel in arquivos:
                path = base / rel
                if not path.is_file():
                    raise FileNotFoundError(
                        f"manifest {manifest_path.name}: arquivo inexistente "
                        f"{rel!r} (cenário {cen_name!r}, fase {fase!r}) — "
                        "medição abortada (nunca conta 0 silencioso)"
                    )
                tokens = budget.estimate_read(path)
                fase_out["arquivos"][rel] = tokens
                fase_out["total"] += tokens
            cen_out["fases"][fase] = fase_out
            cen_out["total"] += fase_out["total"]
        result["cenarios"][cen_name] = cen_out
    return result


def render_markdown(result: dict, manifest_name: str) -> str:
    """Renderiza o resultado como markdown determinístico (sem timestamps)."""
    lines: list[str] = [
        f"# Orçamento de tokens de instrução — {result['version']}",
        "",
        "Instrumento: `tools/measure_tokens.py` — heurística `len(utf-8)//4`",
        "(canônica de `helpers._context_budget`, ADR-024). Manifest:",
        f"`tools/token-manifests/{manifest_name}`. Reproduzir:",
        "",
        "```",
        f"python tools/measure_tokens.py --manifest tools/token-manifests/{manifest_name}",
        "```",
        "",
    ]
    if result.get("descricao"):
        lines += [result["descricao"], ""]
    if result.get("nota"):
        lines += ["> **Nota metodológica:** " + result["nota"], ""]
    for cen_name, cen in result["cenarios"].items():
        lines.append(f"## Cenário `{cen_name}` — total **{cen['total']:,} tokens**")
        if cen["descricao"]:
            lines.append("")
            lines.append(cen["descricao"])
        lines.append("")
        lines.append("| Fase | Arquivos | Tokens |")
        lines.append("|---|---:|---:|")
        for fase, fdata in cen["fases"].items():
            lines.append(
                f"| {fase} | {len(fdata['arquivos'])} | {fdata['total']:,} |"
            )
        lines.append(f"| **TOTAL** | | **{cen['total']:,}** |")
        lines.append("")
    return "\n".join(lines).replace(",", ".")  # separador de milhar pt-BR


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        result = measure_manifest(args.manifest)
    except FileNotFoundError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    md = render_markdown(result, args.manifest.name)
    if args.out is not None:
        args.out.write_text(md, encoding="utf-8")
        print(f"gravado: {args.out}")
    for cen_name, cen in result["cenarios"].items():
        print(f"{cen_name}: {cen['total']} tokens")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
