"""Validador canônico de wikilinks Obsidian (`[[ADR-NNN]]` / `[[RS-NNN]]` / `[[WF-NN]]`).

Propósito (ADR-033 + RS-PA-011): garantir que wikilinks em artefatos canônicos
NOVOS (pós-v4.5.0) resolvem para arquivos existentes em 4 árvores canônicas
(`ADRs/`, `agents/`, `plano-implementacao-*/`, `memory/`) + `.md`
na raiz do workspace. Legados (`[texto](path)`) NÃO são reescritos — o parser só
captura `[[..]]` (cláusula §13.5 / §6.4.5).

Entrada: arquivos `.md` (escopo --all / --staged / --scope=new).
Saída: `ValidationReport`; CLI imprime relatório + `sys.exit(0 if not broken else 1)`.

Stdlib only (re / pathlib / subprocess / argparse) — zero deps; pip-audit preservado.

Exemplos CLI (CWD = a pasta engine, ex.: `A+ AGENTS/engine/`):
    python -m helpers._validate_wikilinks --all
    python -m helpers._validate_wikilinks --staged
    python -m helpers._validate_wikilinks --scope=new --workspace-root ../
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import namedtuple
from pathlib import Path
from typing import Literal

try:  # consumo do helper canônico de paths (SSOT R-07 — não recriar lógica)
    from . import _paths  # type: ignore  # modo pacote: python -m helpers._validate_wikilinks
except ImportError:  # pragma: no cover
    try:
        import _paths  # type: ignore  # modo script: helpers/ em sys.path[0] (_paths é sibling)
    except ImportError:
        _paths = None  # type: ignore  # último recurso: fallback literal defensivo abaixo

Wikilink = namedtuple("Wikilink", ["raw", "target", "line", "file"])
ValidationReport = namedtuple(
    "ValidationReport", ["broken", "total_parsed", "scope", "files_scanned"]
)
# G-b lint (GAP-102 / v5.3.0): wikilink de ADR em PROSA fora de backtick.
BareAdrViolation = namedtuple("BareAdrViolation", ["raw", "line", "file"])

WIKILINK_RE = re.compile(r"\[\[([^\]\n]+)\]\]")
FENCED_BLOCK_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
# G-b: só ADR wikilinks (a lente Obsidian de ADRs é a fonte do antipadrão crônico).
ADR_WIKILINK_RE = re.compile(r"\[\[\s*ADR-\d{3}[^\]\n]*\]\]")

# Segmentos canônicos relativos à raiz lógica de `A+ AGENTS`, derivados do SSOT
# _paths (R-07) em vez de literais de layout — preservando a semântica relativa
# ao workspace_root PARAMETRIZÁVEL do validador (`--workspace-root` / testes) e
# seguindo o repoint de MB-03 / a raiz self-contained de F4 (ADR-043)
# automaticamente. Fallback literal defensivo só se _paths indisponível
# (ambiente quebrado — marker sempre achável de _paths).
def _seg_rel_aplus(p: Path) -> str:
    aplus = _paths._aplus_root()
    return p.relative_to(aplus).as_posix()


if _paths is not None:
    try:
        _ADRS_SEG = _seg_rel_aplus(_paths.adrs_dir())
        _AGENTS_SEG = _seg_rel_aplus(_paths.agents_dir())
        _MEMORY_SEG = _seg_rel_aplus(_paths.memory_dir())
        _MANUAL_SEG = _seg_rel_aplus(_paths.manual_dir())
    except Exception:  # pragma: no cover - marker ausente (ambiente quebrado)
        _ADRS_SEG, _AGENTS_SEG, _MEMORY_SEG, _MANUAL_SEG = "ADRs", "agents", "memory", "manual"
else:  # pragma: no cover
    _ADRS_SEG, _AGENTS_SEG, _MEMORY_SEG, _MANUAL_SEG = "ADRs", "agents", "memory", "manual"

# manual/ entrou em MB-03 (MANUAL-OPERACIONAL movido p/ manual/); incluído nos
# roots para que [[MANUAL-OPERACIONAL-...]] resolva no novo layout.
SEARCH_ROOTS_RELATIVE = [_ADRS_SEG, _AGENTS_SEG, _MEMORY_SEG, _MANUAL_SEG]
BASELINE_RELATIVE = f"{_MEMORY_SEG}/wikilinks-baseline.txt"


def _default_workspace_root() -> Path:
    """Descobre a raiz do workspace (pasta que contém `ADRs/`).

    Ordem: `_paths.find_workspace_root()` (se disponível e contiver ADRs) →
    cwd → cwd.parent (CLI tipicamente roda de `engine/`).
    """
    if _paths is not None:
        try:
            # Raiz lógica self-contained (ADR-043): _aplus_root() já é a pasta que
            # contém ADRs/. Mantém o fallback p/ a âncora do marker por robustez
            # (layouts alternativos / --workspace-root de teste).
            cand = _paths._aplus_root()
            if (cand / "ADRs").is_dir():
                return cand
            root = _paths.find_workspace_root()
            if (root / "ADRs").is_dir():
                return root
        except Exception:
            pass
    cwd = Path.cwd()
    if (cwd / "ADRs").is_dir():
        return cwd
    if (cwd.parent / "ADRs").is_dir():
        return cwd.parent
    return cwd


def _strip_code_blocks(text: str) -> str:
    """Remove fenced ```...``` e inline `...` antes do parse (code blocks ignorados)."""
    text = FENCED_BLOCK_RE.sub("", text)
    text = INLINE_CODE_RE.sub("", text)
    return text


# ─────────────────────────────────────────────────────────────────────────────
# G-b LINT (GAP-102 / v5.3.0) — wikilink de ADR BARE na PROSA fora de backtick.
#
# Antipadrão crônico (5 reincidências em memory/antipatterns): citar `[[ADR-NNN]]`
# fora de inline-code na prosa de artefatos varridos quebra o gate de wikilinks.
# Este lint torna a disciplina EXECUTÁVEL (não dependente de revisão humana):
# FALHA se um `[[ADR-NNN]]` aparecer FORA de fenced/inline code na prosa.
#
# EXCEÇÃO ADR-033 / INV-033-01 (CRÍTICA): os ARQUIVOS sob `ADRs/` usam `[[ADR-NNN]]`
# bare POR DESIGN (lente Obsidian opt-in) — o lint NÃO os fiscaliza. A MESMA
# justificativa cobre artefatos de LENTE Obsidian (ex.: `_DASHBOARD.md`,
# `tipo: dashboard` no frontmatter): são VIEWS read-only que usam bare por design,
# não prosa-com-citações. O lint mira só o antipadrão crônico = bare na PROSA.
# ─────────────────────────────────────────────────────────────────────────────

# Frontmatter `tipo: dashboard` (lente Obsidian/Dataview) — opt-in à exceção bare.
_DASHBOARD_FM_RE = re.compile(r"^---\s*\n.*?^\s*tipo:\s*dashboard\b", re.DOTALL | re.MULTILINE)


def _path_is_adr_doc(path: Path, adrs_seg: str = _ADRS_SEG) -> bool:
    """True se `path` está sob a árvore `ADRs/` (exceção ADR-033/INV-033-01).

    Compara componentes do path (last segment do _ADRS_SEG, ex.: 'ADRs') — robusto
    a paths relativos/absolutos e a `_ADRS_SEG` ser composto.
    """
    adr_dir_name = Path(adrs_seg).name  # 'ADRs' (mesmo se _ADRS_SEG vier composto)
    return adr_dir_name in Path(path).parts


def _is_obsidian_lens(text: str) -> bool:
    """True se o conteúdo declara `tipo: dashboard` no frontmatter (lente Obsidian
    opt-in — mesma justificativa da exceção ADR-033: view read-only, bare por design)."""
    return bool(_DASHBOARD_FM_RE.search(text))


def lint_bare_adr_wikilinks_in_text(
    text: str, file: Path | None = None
) -> list[BareAdrViolation]:
    """PURA: retorna os `[[ADR-NNN]]` que aparecem FORA de code (fenced/inline) no
    `text`. Determinística. Não aplica a exceção ADR-033 (cabe ao caller por-arquivo).

    Estratégia: mascara o conteúdo de code blocks por linhas-em-branco (preservando
    a numeração de linha), depois varre cada linha por `ADR_WIKILINK_RE`.
    """
    # Substitui code por espaços do MESMO comprimento (preserva offsets/linhas).
    masked = FENCED_BLOCK_RE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
    masked = INLINE_CODE_RE.sub(lambda m: " " * len(m.group(0)), masked)
    out: list[BareAdrViolation] = []
    for line_no, line in enumerate(masked.splitlines(), start=1):
        for m in ADR_WIKILINK_RE.finditer(line):
            out.append(
                BareAdrViolation(raw=m.group(0).strip(), line=line_no, file=file)
            )
    return out


def lint_bare_adr_wikilinks(
    files: list[Path], *, adrs_seg: str = _ADRS_SEG
) -> list[BareAdrViolation]:
    """Lint de 1ª classe (GAP-102): varre `files` e retorna as violações de
    `[[ADR-NNN]]` BARE na prosa, RESPEITANDO a exceção ADR-033 (arquivos sob `ADRs/`
    são isentos — usam bare por design). Saída vazia ⇒ PASS. Determinística."""
    violations: list[BareAdrViolation] = []
    for f in files:
        f = Path(f)
        if _path_is_adr_doc(f, adrs_seg):  # INV-033-01: ADRs/ isentos (bare opt-in)
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except OSError:
            continue
        if _is_obsidian_lens(text):  # lente Obsidian (tipo: dashboard) — bare por design
            continue
        violations.extend(lint_bare_adr_wikilinks_in_text(text, f))
    return sorted(violations, key=lambda v: (str(v.file), v.line, v.raw))


def _normalize_target(target: str) -> str:
    """`[[file#anchor|alias]]` → `file`. Strip de alias, anchor, `.md` e espaços."""
    t = target.split("|", 1)[0]
    t = t.split("#", 1)[0]
    t = t.strip()
    if t.endswith(".md"):
        t = t[:-3]
    return t


def parse_wikilinks(md_path: Path) -> list[Wikilink]:
    """Parseia `md_path`, ignorando fenced/inline code. Retorna lista de Wikilink."""
    try:
        text = Path(md_path).read_text(encoding="utf-8")
    except Exception:
        return []
    stripped = _strip_code_blocks(text)
    out: list[Wikilink] = []
    for line_no, line in enumerate(stripped.splitlines(), start=1):
        for m in WIKILINK_RE.findall(line):
            out.append(
                Wikilink(
                    raw=f"[[{m}]]",
                    target=_normalize_target(m),
                    line=line_no,
                    file=Path(md_path),
                )
            )
    return out


def _search_roots(workspace_root: Path) -> list[Path]:
    roots = [workspace_root / r for r in SEARCH_ROOTS_RELATIVE]
    roots += list(workspace_root.glob("plano-implementacao-*"))
    return [r for r in roots if r.exists()]


def resolve_wikilink(target: str, search_roots: list[Path]) -> Path | None:
    """Resolve `target` (ex.: 'ADR-031', 'RS-PA-011', 'WF-17', '10-Sentinel-Agent').

    Case-sensitive (comparação em Python — robusto mesmo em FS case-insensitive).
    Retorna o primeiro Path canônico ou None.
    """
    target = _normalize_target(target)
    if not target:
        return None
    workspace_root = search_roots[0].parent if search_roots else Path.cwd()
    # Heurística por prefixo
    if target.startswith("ADR-"):
        adr_dir = workspace_root / _ADRS_SEG
        if adr_dir.is_dir():
            for p in sorted(adr_dir.rglob("*.md")):
                if p.name.startswith(target):
                    return p
        return None
    if target.startswith("RS-"):
        mem = workspace_root / _MEMORY_SEG
        candidates = []
        if (mem / "rs-log.md").exists():
            candidates.append(mem / "rs-log.md")
        candidates += sorted(mem.glob("*.md")) if mem.is_dir() else []
        for p in candidates:
            try:
                if target in p.read_text(encoding="utf-8"):
                    return p
            except Exception:
                continue
        for sub in workspace_root.glob("plano-implementacao-*"):
            for p in sub.rglob("*.md"):
                try:
                    if target in p.read_text(encoding="utf-8"):
                        return p
                except Exception:
                    continue
        return None
    if target.startswith("WF-"):
        wf = workspace_root / _MEMORY_SEG / "workflows.md"
        if wf.exists():
            try:
                if target in wf.read_text(encoding="utf-8"):
                    return wf
            except Exception:
                pass
        return None
    # Name match genérico (case-sensitive) cross-pasta + raiz do workspace
    for root in search_roots:
        for p in sorted(root.rglob("*.md")):
            if p.stem == target:
                return p
    for p in sorted(workspace_root.glob("*.md")):
        if p.stem == target:
            return p
    return None


def _load_baseline(workspace_root: Path) -> set[str]:
    """Lê `wikilinks-baseline.txt` (1 path relativo por linha). Set vazio se ausente."""
    bp = workspace_root / BASELINE_RELATIVE
    if not bp.exists():
        return set()
    return {
        line.strip()
        for line in bp.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def _get_staged_md_files(workspace_root: Path) -> list[Path]:
    """`git diff --cached --name-only` → apenas `.md`. Degradação graciosa sem git."""
    try:
        proc = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=str(workspace_root),
            shell=False,            # RS-SEG-013/AT-09: nunca shell; argv-lista literal (sem interpolação)
            capture_output=True,
            text=True,
            check=False,
            timeout=15,             # RS-SEG-013: teto anti-DoS (git pendurado não trava a fase)
        )
    except (OSError, FileNotFoundError, subprocess.TimeoutExpired):
        sys.stderr.write("[warn] git indisponível/lento — modo --staged retorna vazio.\n")
        return []
    if proc.returncode != 0:
        sys.stderr.write(
            "[warn] `git diff --cached` falhou (repo não inicializado?) — staged vazio.\n"
        )
        return []
    out = []
    for line in proc.stdout.splitlines():
        p = line.strip()
        if p.endswith(".md"):
            out.append(workspace_root / p)
    return out


def _iter_workspace_md(workspace_root: Path) -> list[Path]:
    files: set[Path] = set()
    for root in _search_roots(workspace_root):
        for p in root.rglob("*.md"):
            files.add(p)
    for p in workspace_root.glob("*.md"):
        files.add(p)
    return sorted(files)


def validate_workspace(
    scope: Literal["all", "staged", "new"], workspace_root: Path
) -> ValidationReport:
    """Orquestra parse + resolve sobre o escopo selecionado."""
    workspace_root = Path(workspace_root)
    roots = _search_roots(workspace_root)

    if scope == "staged":
        files = [f for f in _get_staged_md_files(workspace_root) if f.exists()]
    else:
        files = _iter_workspace_md(workspace_root)
        if scope == "new":
            baseline = _load_baseline(workspace_root)
            files = [
                f
                for f in files
                if f.relative_to(workspace_root).as_posix() not in baseline
            ]

    broken: list[Wikilink] = []
    total = 0
    for f in files:
        for wl in parse_wikilinks(f):
            total += 1
            if resolve_wikilink(wl.target, roots) is None:
                broken.append(wl)
    return ValidationReport(
        broken=broken, total_parsed=total, scope=scope, files_scanned=len(files)
    )


def _format_report(report: ValidationReport, workspace_root: Path) -> str:
    lines = [
        "=== _validate_wikilinks ===",
        f"escopo={report.scope} | arquivos varridos={report.files_scanned} | "
        f"wikilinks parseados={report.total_parsed} | broken={len(report.broken)}",
    ]
    if report.broken:
        lines.append("--- BROKEN ---")
        for wl in report.broken:
            try:
                rel = wl.file.relative_to(workspace_root).as_posix()
            except ValueError:
                rel = str(wl.file)
            hint = ""
            if wl.target.startswith(("ADR-", "RS-", "WF-")):
                hint = "  (checar path canônico do prefixo)"
            lines.append(f"  {rel}:{wl.line}  {wl.raw} -> '{wl.target}' NAO resolve{hint}")
    else:
        lines.append("OK — 0 wikilinks quebrados.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="_validate_wikilinks",
        description="Valida wikilinks [[..]] sobre artefatos canônicos (ADR-033 / RS-PA-011).",
    )
    parser.add_argument("--staged", action="store_true", help="valida apenas staged (.md) via git diff --cached")
    parser.add_argument("--all", dest="all_", action="store_true", help="full workspace scan (CI — RS-PA-011)")
    parser.add_argument("--scope", choices=["all", "staged", "new"], default=None, help="escopo explícito")
    parser.add_argument("--workspace-root", type=Path, default=None, help="raiz do workspace (default: auto)")
    parser.add_argument(
        "--lint-bare-adr",
        action="store_true",
        help="G-b lint (GAP-102): FALHA se [[ADR-NNN]] bare aparecer na prosa fora de "
        "backtick (exceto ADRs/, exceção ADR-033). Standalone — não depende de --scope.",
    )
    args = parser.parse_args(argv)

    workspace_root = args.workspace_root or _default_workspace_root()

    # G-b lint standalone (GAP-102): independe do escopo de resolução.
    if args.lint_bare_adr:
        files = _iter_workspace_md(Path(workspace_root))
        violations = lint_bare_adr_wikilinks(files)
        if violations:
            print("=== G-b lint (wikilink de ADR bare na prosa — GAP-102) ===")
            print(f"violações={len(violations)} (exceção ADR-033: ADRs/ isentos)")
            for v in violations:
                try:
                    rel = Path(v.file).relative_to(workspace_root).as_posix()
                except (ValueError, TypeError):
                    rel = str(v.file)
                print(f"  {rel}:{v.line}  {v.raw}  -> use inline-code/backtick `{v.raw}`")
            return 1
        print("=== G-b lint === OK — 0 wikilink de ADR bare na prosa.")
        return 0

    if args.staged:
        scope = "staged"
    elif args.scope:
        scope = args.scope
    elif args.all_:
        scope = "all"
    else:
        scope = "all"

    report = validate_workspace(scope, workspace_root)  # type: ignore[arg-type]
    print(_format_report(report, Path(workspace_root)))
    return 0 if not report.broken else 1


if __name__ == "__main__":
    raise SystemExit(main())
