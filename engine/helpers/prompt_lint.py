"""prompt_lint — lint transversal prompt↔código (MB-A / ADR-048, Pipeline A+ v6.0.0).

Rede de regressão *lint-first* que resolve TODA referência referenciável dos
prompts dos 13 agentes (`agents/NN-*/NN-*-Agent.md`) contra a SSOT real do
workspace (schemas Pydantic, `_paths`, helpers, disco) e **falha com diff
explícito** em divergência. Mata as classes sistêmicas T1 (drift de
nome/path/enum/next_agent) e T2 (position/version-SSOT) num único lugar,
operacionalizando RS-SEG-021 (AT-02/AT-17), RS-SEG-019 (AT-01), RS-SEG-014
(confinamento de path) e RS-007 (allowlist proibida).

Os 7 tipos de token referenciável coletados de cada agente (passo 1.1):
  1. ``artifact_name`` — nome de artefato (`*-{slug}.md|json|jsonl` + aliases)
  2. ``path``          — caminho repo-relativo para código/recurso
  3. ``version``       — versão SSOT do agente (frontmatter ↔ metadados HTML)
  4. ``phase_label``   — rótulo de fase ``NN-Nome`` (ex.: ``08-Staff``)
  5. ``wikilink``      — ``[[...]]`` (ADR-NNN resolvido contra ``ADRs/``)
  6. ``tipo_projeto``  — valor do enum ``TipoProjeto`` (ContextSchema)
  7. ``next_agent``    — ``next_agent``/``previous_agent`` declarado

Design (R-01 aditividade): módulo PURO e NOVO; **zero** mudança em schemas,
helpers ou prompts existentes. O lint é diagnóstico — produz `LintFinding`s; a
correção dos drifts catalogados (05/08/09/00, formato de next_agent) acontece
nos blocos seguintes (MB-E/MB-J/ADR-055). Por isso a integração à suíte R-01
(passo 1.6) assere PRESENÇA dos drifts catalogados e comportamento determinístico
sobre fixtures sintéticas — nunca AUSÊNCIA de todo finding sobre os agentes reais.

R-07: docstrings/mensagens em PT-BR. RS-SEG-014: nenhum path é resolvido fora da
raiz do workspace; slug é validado pela SSOT (`schemas._base.slug_validator`).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Literal

# ── bootstrap de path (engine/ é a raiz importável) ───────────────────────────
_ENGINE = Path(__file__).resolve().parent.parent  # engine/
if str(_ENGINE) not in sys.path:
    sys.path.insert(0, str(_ENGINE))

from helpers._paths import (  # noqa: E402
    PHASE_LABELS,
    adrs_dir,
    agents_dir,
    find_workspace_root,
)
from schemas._base import slug_validator  # noqa: E402
from schemas.context_schema import TipoProjeto  # noqa: E402

# ─────────────────────────────────────────────────────────────────────────────
# Constantes canônicas (SSOT derivada de código real)
# ─────────────────────────────────────────────────────────────────────────────

#: Kinds de token (passo 1.1) — strings estáveis usadas em LintToken/LintFinding.
KIND_ARTIFACT = "artifact_name"
KIND_PATH = "path"
KIND_VERSION = "version"
KIND_PHASE_LABEL = "phase_label"
KIND_WIKILINK = "wikilink"
KIND_TIPO_PROJETO = "tipo_projeto"
KIND_NEXT_AGENT = "next_agent"

TOKEN_KINDS: tuple[str, ...] = (
    KIND_ARTIFACT,
    KIND_PATH,
    KIND_VERSION,
    KIND_PHASE_LABEL,
    KIND_WIKILINK,
    KIND_TIPO_PROJETO,
    KIND_NEXT_AGENT,
)

Severity = Literal["error", "warn"]

#: id-do-agente canônico (chaves de PHASE_LABELS): "00-brief".."12-retrospective".
CANONICAL_AGENT_IDS: frozenset[str] = frozenset(PHASE_LABELS)

#: prefixo numérico → rótulo canônico ("08" → "08-Staff").
NN_TO_LABEL: dict[str, str] = {key.split("-", 1)[0]: val for key, val in PHASE_LABELS.items()}

#: valores canônicos do enum tipo_projeto (ContextSchema é a SSOT — ADR-055).
CANONICAL_TIPO_PROJETO: frozenset[str] = frozenset(TipoProjeto.__args__)  # type: ignore[attr-defined]

#: stems canônicos de artefato (Templates/ + saídas-de-fase conhecidas).
CANONICAL_ARTIFACT_STEMS: frozenset[str] = frozenset({
    "context",
    "escopo",
    "brainstorm-state",
    "threat-model-report",
    "implementation-log",
    "test-report",
    "security-report",
    "observability-report",
    "staff-review",          # nome de handoff #06→#08 (StaffReviewSchema)
    "relatorio-staff",       # nome roteado canônico (ADR-042)
    "docs-report",
    "sentinel-report",
    "review-report",
    "retrospective",
})

#: aliases de artefato catalogados como DRIFT (T1) → forma canônica esperada.
ARTIFACT_DRIFT_ALIASES: dict[str, str] = {
    "staff-review-report": "relatorio-staff-{slug}.md / staff-review-{slug}.md",
}

#: tokens de segredo proibidos (RS-007). Casados como referência de arquivo.
SECRET_PATTERNS: tuple[str, ...] = (
    r"\.env(?:\.[a-z]+)?",
    r"[\w./-]+\.pem",
    r"[\w./-]+\.key",
    r"[\w./-]+\.p12",
    r"credentials\.json",
    r"secrets?\.(?:json|ya?ml|toml|txt|py)",
)

#: termos que indicam contexto de NEGAÇÃO ("nunca leia .env") — desarma RS-007.
_SECRET_NEGATION = re.compile(
    r"nunca|never|jam[aá]is|n[aã]o\s+(?:ler|lid|le[ia]|exec)|proib|exclua|exclu[ií]|"
    r"sec-002|allowlist\s+proibida|\.gitignore|sens[ií]ve",
    re.IGNORECASE,
)

#: verbo de LEITURA/USO na MESMA linha — só então uma referência a segredo é
#: leitura/uso (não mera citação de guardrail). Mantém RS-007 de alto-sinal.
_SECRET_READ_VERB = re.compile(
    r"read_file|open\s*\(|\bload\b|\bcat\s|\bleia\b|\bler\b|carreg|"
    r"source\s|=\s*open|os\.environ|getenv|dotenv",
    re.IGNORECASE,
)

#: raízes top-level reconhecidas para o token `path` (resolução contra disco).
_PATH_ROOTS = ("engine", "agents", "tests", "memory", "ADRs", "Templates", "docs")

# ── caps de tamanho ADR-027 / RS-SEG-016 (MB-D passo 3.4) ─────────────────────
#: agentes decompostos (orquestrador + sub-agentes) — cap de LINHAS no orquestrador.
DECOMPOSED_ORCHESTRATORS: frozenset[str] = frozenset(
    # MB-E (ADR-053): 08-staff decomposto em orquestrador-fino + 08a..08e → cap de linhas ativo.
    {"01-brainstorm", "02-threat", "03-plan", "08-staff", "10-sentinel"}
)
SUBAGENT_BYTE_CAP = 5120          # INV-027-05: cada sub-agente .md < 5120 bytes
ORCHESTRATOR_LINE_CAP = 200       # INV-027-05: orquestrador decomposto <= 200 linhas
MONOLITHIC_SOFT_TARGET = 50000    # alvo advisório p/ monolíticos (candidatos a redução)
KIND_SIZE_CAP = "size_cap"

_RE_SUBAGENT = re.compile(r"^\d{2}[a-z]-.*\.md$")

# ── regexes de coleta ─────────────────────────────────────────────────────────
_RE_FENCE = re.compile(r"^---\s*$", re.MULTILINE)
_RE_HTML_COMMENT = re.compile(r"<!--(.*?)-->", re.DOTALL)
_RE_KV = lambda key: re.compile(rf"^\s*{key}\s*:\s*(.+?)\s*$", re.MULTILINE)  # noqa: E731

_RE_ARTIFACT = re.compile(
    r"([a-z][a-z0-9]*(?:-[a-z0-9]+)*)-\{slug\}\.(md|json|jsonl)"
)
_RE_ARTIFACT_BARE = re.compile(r"\b(staff-review-report)\b")
_RE_PATH = re.compile(
    r"(?<![\w./-])((?:" + "|".join(_PATH_ROOTS) + r")/[\w./{}-]+\.[a-z]{1,5})"
)
_RE_PHASE_LABEL = re.compile(r"\b(0\d|1[0-2])-([A-Z][a-zA-Z]+)\b")
_RE_WIKILINK = re.compile(r"\[\[([^\]]+)\]\]")
_RE_ADR_REF = re.compile(r"^ADR-(\d{3})$")
_RE_TIPO_PROJETO = re.compile(
    r"tipo_projeto[^\n]*?(?:[=:∈]|valores can[oô]nicos)[^\n]*", re.IGNORECASE
)
_RE_QUOTED = re.compile(r'["`]([^"`\n]{1,40})["`]')


# ─────────────────────────────────────────────────────────────────────────────
# Estruturas de dado
# ─────────────────────────────────────────────────────────────────────────────
@dataclass(frozen=True)
class LintToken:
    """Um token referenciável coletado de um prompt de agente (passo 1.1)."""

    agent_id: str
    kind: str
    value: str
    line: int


@dataclass(frozen=True)
class LintFinding:
    """Divergência prompt↔SSOT, com diff explícito (expected vs found)."""

    agent_id: str
    kind: str
    value: str
    message: str
    expected: str | None = None
    severity: Severity = "error"
    line: int = 0

    def as_diff(self) -> str:
        loc = f"{self.agent_id}:{self.line}" if self.line else self.agent_id
        head = f"[{self.severity.upper()}] {loc} ({self.kind}): {self.message}"
        if self.expected is not None:
            return f"{head}\n    - encontrado: {self.value!r}\n    + esperado:  {self.expected!r}"
        return f"{head}\n    - encontrado: {self.value!r}"


@dataclass
class LintReport:
    """Resultado agregado do lint sobre 1+ agentes."""

    findings: list[LintFinding] = field(default_factory=list)
    tokens: list[LintToken] = field(default_factory=list)
    agents_scanned: list[str] = field(default_factory=list)

    @property
    def errors(self) -> list[LintFinding]:
        return [f for f in self.findings if f.severity == "error"]

    @property
    def warnings(self) -> list[LintFinding]:
        return [f for f in self.findings if f.severity == "warn"]

    @property
    def ok(self) -> bool:
        """Verdadeiro quando não há findings de severidade ``error``."""
        return not self.errors

    def by_kind(self, kind: str) -> list[LintFinding]:
        return [f for f in self.findings if f.kind == kind]

    def tokens_by_kind(self, kind: str) -> list[LintToken]:
        return [t for t in self.tokens if t.kind == kind]

    def format_diff(self, *, only_errors: bool = False) -> str:
        items = self.errors if only_errors else self.findings
        if not items:
            return "prompt_lint: 0 divergências."
        return "\n".join(f.as_diff() for f in items)


# ─────────────────────────────────────────────────────────────────────────────
# Descoberta + parsing
# ─────────────────────────────────────────────────────────────────────────────
def discover_agent_files(base: Path | None = None) -> list[Path]:
    """Os 13 prompts top-level de agente (`agents/NN-*/NN-*-Agent.md`)."""
    root = base if base is not None else agents_dir()
    found: list[Path] = []
    for agent_id in PHASE_LABELS:
        nn = agent_id.split("-", 1)[0]
        matches = sorted(root.glob(f"{nn}-*/{nn}-*-Agent.md"))
        found.extend(matches)
    return found


def agent_id_from_path(path: Path) -> str:
    """Deriva o id-do-agente canônico a partir do nome do arquivo (`NN`)."""
    nn = path.name.split("-", 1)[0]
    return NN_TO_LABEL.get(nn, path.stem).lower() if nn in NN_TO_LABEL else path.stem


def discover_subagent_files(base: Path | None = None) -> list[Path]:
    """Sub-agentes `NN[a-z]-*.md` (ex.: `01a-captura.md`, `10b-web-search.md`)."""
    root = base if base is not None else agents_dir()
    return sorted(p for p in root.rglob("*.md") if _RE_SUBAGENT.match(p.name))


def check_size_caps(base: Path | None = None) -> list[LintFinding]:
    """Fiscaliza os caps de tamanho ADR-027 / RS-SEG-016 (passo 3.4 · AT-11).

    * sub-agente `NN[a-z]-*.md` ≥ 5120 bytes → ``error`` (INV-027-05);
    * orquestrador decomposto (#01/#02/#03/#10) > 200 linhas → ``error``;
    * agente monolítico > alvo advisório → ``warn`` (candidato a redução).
    """
    findings: list[LintFinding] = []
    for path in discover_agent_files(base):
        aid = agent_id_from_path(path)
        size = path.stat().st_size
        n_lines = len(path.read_text(encoding="utf-8").splitlines())
        if aid in DECOMPOSED_ORCHESTRATORS:
            if n_lines > ORCHESTRATOR_LINE_CAP:
                findings.append(LintFinding(
                    aid, KIND_SIZE_CAP, f"{n_lines}L",
                    "orquestrador decomposto excede o cap de linhas (ADR-027 INV-027-05)",
                    expected=f"<= {ORCHESTRATOR_LINE_CAP} linhas", severity="error",
                ))
        elif size > MONOLITHIC_SOFT_TARGET:
            findings.append(LintFinding(
                aid, KIND_SIZE_CAP, f"{size}B",
                "agente monolítico acima do alvo de redução — candidato a "
                "externalização/decomposição (RS-SEG-016 / AT-11)",
                expected=f"<= {MONOLITHIC_SOFT_TARGET}B (alvo advisório)", severity="warn",
            ))
    for path in discover_subagent_files(base):
        size = path.stat().st_size
        if size >= SUBAGENT_BYTE_CAP:
            findings.append(LintFinding(
                path.stem, KIND_SIZE_CAP, f"{size}B",
                "sub-agente excede o cap de bytes (ADR-027 INV-027-05 / RS-SEG-016)",
                expected=f"< {SUBAGENT_BYTE_CAP} bytes", severity="error",
            ))
    return findings


def over_cap_ids(base: Path | None = None) -> set[str]:
    """Conjunto de ids (agente/sub-agente) com violação de cap ``error`` (line-independent)."""
    return {f.agent_id for f in check_size_caps(base) if f.severity == "error"}


# ─────────────────────────────────────────────────────────────────────────────
# Subagents nativos do Claude Code (.claude/agents/*.md) — REL-04.1/04.2 (C5)
# ─────────────────────────────────────────────────────────────────────────────
#: cap de linhas por subagent nativo v6 (REL-04.2: "nenhum prompt de agente >300").
NATIVE_SUBAGENT_LINE_CAP = 300
KIND_NATIVE_CAP = "native_cap"
KIND_PROTOCOL_DRIFT = "protocol_drift"

#: Fingerprints dos blocos de protocolo extraídos para a skill `protocolos-aplus`
#: (C3). Um subagent v6 deve CITAR a skill, nunca REPRODUZIR o bloco inline
#: (REL-04.1). Cada regra: (id, regex, min_ocorrências_para_drift). Os padrões
#: casam o CONTEÚDO normativo verbatim, não paráfrases curtas nem referências —
#: os 3-5 invariantes que o subagent carrega inline não disparam.
_DRIFT_FINGERPRINTS: tuple[tuple[str, re.Pattern, int], ...] = (
    # Tabela INJ reproduzida (≥3 linhas `| INJ-NN |`) — deve virar referência.
    ("inj-table", re.compile(r"\|\s*INJ-\d{2}\s*\|"), 3),
    # Célula da tabela das 3 zonas com as tags literais (reprodução do bloco).
    ("tres-zonas-tabela", re.compile(r"<project_context>\.\.\.</project_context>"), 1),
    # Bloco de código do roteamento ADR-040 reproduzido (import + phase_dir).
    ("roteamento-bloco", re.compile(r"from\s+helpers\._paths\s+import\s+phase_dir"), 1),
)


def claude_agents_dir(base: Path | None = None) -> Path:
    """Diretório dos subagents nativos (`.claude/agents/`) na raiz do workspace.

    ADR-021: o `.claude/` é cidadão de primeira classe do harness. Resolve a
    partir de `find_workspace_root()` (mesmo marker do `_paths`, ADR-043) — sem
    hardcode. Pode NÃO existir ainda (v6 é construída aditivamente): o caller
    trata ausência como conjunto vazio.
    """
    root = base if base is not None else find_workspace_root()
    return root / ".claude" / "agents"


def discover_native_subagents(base: Path | None = None) -> list[Path]:
    """Subagents nativos v6 (`.claude/agents/*.md`). Vazio se o diretório não
    existir (v6 ainda não construída) — nunca levanta."""
    d = claude_agents_dir(base)
    if not d.is_dir():
        return []
    return sorted(p for p in d.glob("*.md") if p.is_file())


def check_native_subagents(base: Path | None = None) -> list[LintFinding]:
    """Fiscaliza os subagents nativos v6 (REL-04.1/04.2):

    * > ``NATIVE_SUBAGENT_LINE_CAP`` linhas → ``error`` (altitude certa);
    * bloco de protocolo da skill reproduzido inline → ``error`` (drift — o
      subagent deve citar `protocolos-aplus`, não reproduzir).

    Retorna [] quando `.claude/agents/` não existe (v6 aditiva).
    """
    findings: list[LintFinding] = []
    for path in discover_native_subagents(base):
        aid = path.stem
        text = path.read_text(encoding="utf-8")
        n_lines = len(text.splitlines())
        if n_lines > NATIVE_SUBAGENT_LINE_CAP:
            findings.append(LintFinding(
                aid, KIND_NATIVE_CAP, f"{n_lines}L",
                "subagent nativo excede o cap de linhas (REL-04.2 — altitude certa)",
                expected=f"<= {NATIVE_SUBAGENT_LINE_CAP} linhas", severity="error",
            ))
        for fp_id, regex, min_occ in _DRIFT_FINGERPRINTS:
            if len(regex.findall(text)) >= min_occ:
                findings.append(LintFinding(
                    aid, KIND_PROTOCOL_DRIFT, fp_id,
                    "protocolo reproduzido inline — cite a skill `protocolos-aplus` "
                    "em vez de reproduzir o bloco (REL-04.1)",
                    expected="referência à skill (progressive disclosure)", severity="error",
                ))
    return findings


def native_subagent_findings(base: Path | None = None) -> set[str]:
    """Ids de subagents nativos com finding ``error`` (cap ou drift)."""
    return {f.agent_id for f in check_native_subagents(base) if f.severity == "error"}


def _split_sections(text: str) -> tuple[str, str, str]:
    """Separa (frontmatter, bloco_comentario_html, corpo) de um prompt de agente."""
    fences = list(_RE_FENCE.finditer(text))
    frontmatter, rest = "", text
    if len(fences) >= 2:
        frontmatter = text[fences[0].end():fences[1].start()]
        rest = text[fences[1].end():]
    comment = ""
    m = _RE_HTML_COMMENT.search(rest)
    if m:
        comment = m.group(1)
    return frontmatter, comment, rest


def _line_of(text: str, idx: int) -> int:
    return text.count("\n", 0, idx) + 1


# ─────────────────────────────────────────────────────────────────────────────
# Coleta de tokens (passo 1.1)
# ─────────────────────────────────────────────────────────────────────────────
def collect_tokens(path: Path) -> list[LintToken]:
    """Extrai os 7 tipos de token referenciável de um prompt de agente."""
    text = path.read_text(encoding="utf-8")
    agent_id = agent_id_from_path(path)
    frontmatter, comment, _ = _split_sections(text)
    tokens: list[LintToken] = []

    def add(kind: str, value: str, idx_in: str = "", base: str = "") -> None:
        line = _line_of(text, text.find(value)) if value and value in text else 0
        tokens.append(LintToken(agent_id, kind, value, line))

    # 3) version — frontmatter + metadados HTML (pode haver duas; F9 se diferirem)
    for blob in (frontmatter, comment):
        m = _RE_KV("version").search(blob)
        if m:
            add(KIND_VERSION, m.group(1).strip().strip('"\''))

    # 7) next_agent / previous_agent — frontmatter + comentário HTML
    for blob in (frontmatter, comment):
        for key in ("next_agent", "previous_agent"):
            m = _RE_KV(key).search(blob)
            if m:
                add(KIND_NEXT_AGENT, m.group(1).strip().strip('"\''))

    # 1) artifact_name — *-{slug}.ext + alias bare catalogado
    for m in _RE_ARTIFACT.finditer(text):
        tokens.append(LintToken(agent_id, KIND_ARTIFACT, m.group(0), _line_of(text, m.start())))
    for m in _RE_ARTIFACT_BARE.finditer(text):
        tokens.append(LintToken(agent_id, KIND_ARTIFACT, m.group(1), _line_of(text, m.start())))

    # 2) path — caminhos repo-relativos
    for m in _RE_PATH.finditer(text):
        tokens.append(LintToken(agent_id, KIND_PATH, m.group(1), _line_of(text, m.start())))

    # 4) phase_label — NN-Nome (00..12)
    for m in _RE_PHASE_LABEL.finditer(text):
        tokens.append(LintToken(agent_id, KIND_PHASE_LABEL, m.group(0), _line_of(text, m.start())))

    # 5) wikilink
    for m in _RE_WIKILINK.finditer(text):
        tokens.append(LintToken(agent_id, KIND_WIKILINK, m.group(1).strip(), _line_of(text, m.start())))

    # 6) tipo_projeto — valores citados na vizinhança de uma menção ao enum
    for m in _RE_TIPO_PROJETO.finditer(text):
        line = _line_of(text, m.start())
        for q in _RE_QUOTED.finditer(m.group(0)):
            val = q.group(1).strip()
            if val and not val.startswith("["):
                tokens.append(LintToken(agent_id, KIND_TIPO_PROJETO, val, line))
        # também casa o vocabulário pipe-separado "CLI | API | ... | Outro"
        for piece in re.findall(r"\b([A-ZÀ-Ú][A-Za-zÀ-ú ]{1,28})\b", m.group(0)):
            piece = piece.strip()
            if piece and piece.lower() not in ("tipo", "valores", "ou", "equivalente"):
                tokens.append(LintToken(agent_id, KIND_TIPO_PROJETO, piece, line))

    return tokens


# ─────────────────────────────────────────────────────────────────────────────
# Resolução por kind (passos 1.2 / 1.4) — cada um devolve findings
# ─────────────────────────────────────────────────────────────────────────────
def canonical_agent_id(raw: str) -> str | None:
    """Normaliza um `next_agent`/`previous_agent` para a chave canônica, ou None."""
    s = raw.strip().strip('"\'').lower()
    s = re.sub(r"\s*\(#\d+\)\s*$", "", s).strip()
    s = re.sub(r"-agent$", "", s).strip()
    return s if s in CANONICAL_AGENT_IDS else None


def _resolve_next_agent(tok: LintToken) -> LintFinding | None:
    raw = tok.value
    if raw in CANONICAL_AGENT_IDS:
        return None  # forma canônica exata
    target = canonical_agent_id(raw)
    if target is None:
        return LintFinding(
            tok.agent_id, tok.kind, raw,
            "next_agent não resolve contra nenhum id canônico (00-brief..12-retrospective)",
            expected="um de " + ", ".join(sorted(CANONICAL_AGENT_IDS)),
            severity="error", line=tok.line,
        )
    return LintFinding(
        tok.agent_id, tok.kind, raw,
        "next_agent resolve mas o formato diverge do id canônico (RS-SEG-019/AT-01)",
        expected=target, severity="warn", line=tok.line,
    )


def _resolve_phase_label(tok: LintToken) -> LintFinding | None:
    m = _RE_PHASE_LABEL.match(tok.value)
    if not m:
        return None
    nn, name = m.group(1), m.group(2)
    canonical = NN_TO_LABEL.get(nn)
    if canonical is None:
        return LintFinding(
            tok.agent_id, tok.kind, tok.value,
            f"posição de fase fora do range canônico 00-12 (NN={nn})",
            severity="error", line=tok.line,
        )
    if tok.value != canonical:
        return LintFinding(
            tok.agent_id, tok.kind, tok.value,
            "rótulo de fase diverge do canônico (PHASE_LABELS)",
            expected=canonical, severity="warn", line=tok.line,
        )
    return None


def _resolve_tipo_projeto(tok: LintToken) -> LintFinding | None:
    val = tok.value.strip()
    if val in CANONICAL_TIPO_PROJETO:
        return None
    # ignora vocabulário de prosa que não é um valor de enum plausível
    if val.lower() in ("cli", "api", "saas"):  # já cobertos acima (case)
        return None
    # só sinaliza valores que claramente PRETENDEM ser do enum (T1/ADR-055)
    known_drift = {"Ferramenta Interna", "Outro", "Agente de IA",
                   "Agente de Instrução", "FerramentaInterna ", "Agente"}
    if val in known_drift:
        return LintFinding(
            tok.agent_id, tok.kind, val,
            "valor de tipo_projeto diverge do enum canônico TipoProjeto (ADR-055)",
            expected=" | ".join(sorted(CANONICAL_TIPO_PROJETO)),
            severity="warn", line=tok.line,
        )
    return None


def _resolve_wikilink(tok: LintToken, *, adrs: Path | None = None) -> LintFinding | None:
    val = tok.value.strip()
    m = _RE_ADR_REF.match(val)
    if not m:
        return None  # wikilinks não-ADR ficam para _validate_wikilinks (G-b)
    adr_dir = adrs if adrs is not None else adrs_dir()
    if not list(adr_dir.glob(f"ADR-{m.group(1)}-*.md")):
        return LintFinding(
            tok.agent_id, tok.kind, val,
            "wikilink de ADR não resolve contra ADRs/ (referência pendente/órfã)",
            expected=f"arquivo ADR-{m.group(1)}-*.md em ADRs/",
            severity="warn", line=tok.line,
        )
    return None


def _resolve_artifact(tok: LintToken) -> LintFinding | None:
    if tok.value in ARTIFACT_DRIFT_ALIASES:
        return LintFinding(
            tok.agent_id, tok.kind, tok.value,
            "nome de artefato é um alias-drift catalogado (T1 — 08/09/12)",
            expected=ARTIFACT_DRIFT_ALIASES[tok.value], severity="warn", line=tok.line,
        )
    m = _RE_ARTIFACT.match(tok.value)
    if not m:
        return None
    stem = m.group(1)
    if stem not in CANONICAL_ARTIFACT_STEMS:
        return LintFinding(
            tok.agent_id, tok.kind, tok.value,
            "stem de artefato não consta do conjunto canônico (Templates/ + saídas-de-fase)",
            expected="um stem de " + ", ".join(sorted(CANONICAL_ARTIFACT_STEMS)),
            severity="warn", line=tok.line,
        )
    return None


def _resolve_path(tok: LintToken, *, root: Path | None = None) -> LintFinding | None:
    raw = tok.value.strip().rstrip(").,;:")
    # patterns/placeholders não são resolvíveis contra disco
    if "{" in raw or "}" in raw or "*" in raw or "<" in raw or ">" in raw:
        return None
    ws = root if root is not None else find_workspace_root()
    # confinamento (RS-SEG-014): o real-path não pode escapar da raiz
    try:
        resolved = (ws / raw).resolve()
        resolved.relative_to(ws.resolve())
    except (ValueError, OSError):
        return LintFinding(
            tok.agent_id, tok.kind, raw,
            "path escapa da raiz do workspace (violação de confinamento RS-SEG-014)",
            severity="error", line=tok.line,
        )
    if not resolved.exists():
        return LintFinding(
            tok.agent_id, tok.kind, raw,
            "path repo-relativo não existe em disco",
            expected="arquivo/dir existente sob a raiz do workspace",
            severity="warn", line=tok.line,
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Checagens por-arquivo (passos 1.3 / 1.5)
# ─────────────────────────────────────────────────────────────────────────────
def check_position_version(path: Path) -> list[LintFinding]:
    """Reconcilia version-SSOT (frontmatter ↔ comentário HTML) e position (1.3)."""
    text = path.read_text(encoding="utf-8")
    agent_id = agent_id_from_path(path)
    frontmatter, comment, _ = _split_sections(text)
    findings: list[LintFinding] = []

    versions: list[str] = []
    for blob in (frontmatter, comment):
        m = _RE_KV("version").search(blob)
        if m:
            versions.append(m.group(1).strip().strip('"\''))
    if len(versions) >= 2 and len(set(versions)) > 1:
        findings.append(LintFinding(
            agent_id, KIND_VERSION, versions[1],
            "version-SSOT diverge entre frontmatter e metadados HTML (T2/F9)",
            expected=versions[0], severity="error",
        ))

    # position_in_pipeline vs prefixo numérico do agente
    nn = path.name.split("-", 1)[0]
    for blob in (frontmatter, comment):
        m = _RE_KV("position_in_pipeline").search(blob)
        if m and nn.isdigit():
            declared = m.group(1).strip()
            if declared != str(int(nn)):
                findings.append(LintFinding(
                    agent_id, KIND_PHASE_LABEL, declared,
                    "position_in_pipeline diverge do prefixo numérico do arquivo (T2)",
                    expected=str(int(nn)), severity="error",
                ))
    return findings


def check_secrets(path: Path) -> list[LintFinding]:
    """Sinaliza referência a segredo fora de contexto de negação (RS-007, 1.5)."""
    agent_id = agent_id_from_path(path)
    findings: list[LintFinding] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if _SECRET_NEGATION.search(line):
            continue  # "nunca leia .env" / SEC-002 / .gitignore / "exclua" — legítimo
        if not _SECRET_READ_VERB.search(line):
            continue  # mera citação (documentação de guardrail) não é leitura/uso
        for pat in SECRET_PATTERNS:
            m = re.search(pat, line)
            if m:
                if m.group(0).endswith(".example"):
                    continue  # template, não segredo
                findings.append(LintFinding(
                    agent_id, KIND_PATH, m.group(0),
                    "referência a segredo fora de contexto de negação (RS-007)",
                    expected="nenhuma leitura/uso de .env/.key/.pem/credentials/secrets",
                    severity="error", line=lineno,
                ))
                break
    return findings


# ─────────────────────────────────────────────────────────────────────────────
# Orquestração
# ─────────────────────────────────────────────────────────────────────────────
def lint_agent(path: Path, *, root: Path | None = None, adrs: Path | None = None) -> list[LintFinding]:
    """Roda todas as checagens sobre UM prompt de agente."""
    findings: list[LintFinding] = []
    for tok in collect_tokens(path):
        resolver = {
            KIND_NEXT_AGENT: _resolve_next_agent,
            KIND_PHASE_LABEL: _resolve_phase_label,
            KIND_TIPO_PROJETO: _resolve_tipo_projeto,
            KIND_ARTIFACT: _resolve_artifact,
        }.get(tok.kind)
        f = None
        if resolver is not None:
            f = resolver(tok)
        elif tok.kind == KIND_WIKILINK:
            f = _resolve_wikilink(tok, adrs=adrs)
        elif tok.kind == KIND_PATH:
            f = _resolve_path(tok, root=root)
        if f is not None:
            findings.append(f)
    findings.extend(check_position_version(path))
    findings.extend(check_secrets(path))
    return findings


# ─────────────────────────────────────────────────────────────────────────────
# ADR-057 (v5.5.0 / REL-02.2) — prefixos efêmeros-de-ciclo em docs permanentes
# ─────────────────────────────────────────────────────────────────────────────

KIND_EPHEMERAL = "ephemeral_prefix"

#: Prefixos da classe efêmera-de-ciclo (ADR-057). O lookbehind `(?<![\w-])`
#: evita falso-positivo em tokens compostos (ex.: `R-OBS-01` não é `OBS-01`).
EPHEMERAL_TOKEN_RE = re.compile(
    r"(?<![\w-])("
    r"GAP-[A-Z0-9-]*\d+|MB-[A-Z0-9]{1,4}|GR-V[\dX][\w-]*|CO-[A-Z0-9-]*\d+|"
    r"OBS-\d{2}|AT-\d{2}|F44-\d{2}|DESV-\d{2}|DESC-[A-Z0-9-]{2,}|"
    r"INFO-\d{3}|LACUNA-[\w-]+|M44-[A-Z]|DEC-[A-Z0-9][\w.-]+"
    r")\b"
)

#: Qualificador de ciclo na MESMA linha legitima a citação (INV-057-03):
#: versão (vX.Y[.Z]), ciclo REL-NN ou a palavra "ciclo <slug>".
_CYCLE_QUALIFIER = re.compile(r"\bv\d+\.\d+(?:\.\d+)?\b|\bREL-\d{2}\b|\bciclo\b", re.IGNORECASE)

#: Docs permanentes vivos varridos (ADR-057). CHANGELOG é isento (a seção de
#: versão É o qualificador); ADRs/ são isentos (imutáveis — cabeçalho data/versão).
_EPHEMERAL_SCAN_DIRS = ("agents", "manual", "docs")


def collect_ephemeral_occurrences(root: Path | None = None) -> set[str]:
    """Ocorrências efêmeras SEM qualificador de ciclo na linha, como chaves
    estáveis `relpath::TOKEN` (determinístico; POSIX separators)."""
    base = Path(root) if root is not None else find_workspace_root()
    out: set[str] = set()
    files: list[Path] = []
    for sub in _EPHEMERAL_SCAN_DIRS:
        d = base / sub
        if d.is_dir():
            files.extend(p for p in sorted(d.rglob("*.md")) if p.is_file())
    readme = base / "README.md"
    if readme.is_file():
        files.append(readme)
    for p in files:
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = p.relative_to(base).as_posix()
        for line in text.splitlines():
            tokens = EPHEMERAL_TOKEN_RE.findall(line)
            if not tokens or _CYCLE_QUALIFIER.search(line):
                continue
            for t in tokens:
                out.add(f"{rel}::{t}")
    return out


def check_ephemeral_prefixes(
    root: Path | None = None, baseline: frozenset[str] | set[str] = frozenset()
) -> list[LintFinding]:
    """INV-057-03: prefixo efêmero NOVO (fora do baseline) sem qualificador de
    ciclo em doc permanente = error. Baseline só diminui (INV-057-02)."""
    findings: list[LintFinding] = []
    for key in sorted(collect_ephemeral_occurrences(root) - set(baseline)):
        rel, <REDACTED-CONFIG_KEY_GENERIC>::", 1)
        findings.append(LintFinding(
            agent_id=rel,
            kind=KIND_EPHEMERAL,
            value=token,
            message="prefixo efêmero-de-ciclo sem contexto de origem (ADR-057)",
            expected="qualificador de ciclo na linha (vX.Y.Z / REL-NN / 'ciclo <slug>')",
            severity="error",
        ))
    return findings


def run_prompt_lint(
    paths: Iterable[Path] | None = None,
    *,
    root: Path | None = None,
    adrs: Path | None = None,
) -> LintReport:
    """Executa o lint sobre todos os 13 agentes (ou um conjunto explícito)."""
    files = list(paths) if paths is not None else discover_agent_files()
    report = LintReport()
    for path in files:
        report.agents_scanned.append(agent_id_from_path(path))
        report.tokens.extend(collect_tokens(path))
        report.findings.extend(lint_agent(path, root=root, adrs=adrs))
    return report


def _frozen_errors_baseline() -> set[tuple[str, str, str]] | None:
    """Baseline documentado dos drifts v5 CONGELADOS — a MESMA SSOT do gate da
    suíte (`tests/fixtures/prompt_lint_baseline.json`).

    O texto v5 é arquivo morto (`History/agents-v5.3.0` — ADR-072): os drifts
    catalogados nele jamais serão corrigidos; a suíte assere a PRESENÇA deles
    (controle positivo) e a AUSÊNCIA de drift novo (freeze). Ausente/ilegível
    ⇒ ``None`` (a CLI cai no modo estrito, equivalente a ``--all``).
    """
    path = find_workspace_root() / "tests" / "fixtures" / "prompt_lint_baseline.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {tuple(t) for t in data["errors"]}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def main(argv: list[str] | None = None) -> int:
    """CLI: imprime o diff e devolve o exit espelhando o idioma
    ``_validate_wikilinks --scope=new`` vs ``--all``:

    * default — EXIT 1 só para drift NOVO (fora do baseline congelado da v5)
      ou finding de subagent nativo v6; os drifts v5 catalogados são impressos
      como informativos (texto arquivado — nunca serão corrigidos);
    * ``--all`` — EXIT 1 para QUALQUER finding de erro (modo estrito).

    Cobre os prompts v5 (`agents/` — camada de leitura arquivada) E os
    subagents nativos v6 (`.claude/agents/` — cap ≤300 + drift de protocolo,
    REL-04.1/04.2). O namespace v6 é aditivo: ausente ⇒ zero findings.
    """
    parser = argparse.ArgumentParser(
        prog="prompt_lint",
        description="Lint transversal prompt↔código (ADR-048).",
    )
    parser.add_argument(
        "--all", action="store_true",
        help="modo estrito: EXIT 1 para qualquer erro, inclusive os drifts v5 "
             "congelados no baseline (default: só drift NOVO ou nativo v6).",
    )
    args = parser.parse_args(argv)

    report = run_prompt_lint()
    native = check_native_subagents()
    native_errors = [f for f in native if f.severity == "error"]
    print(report.format_diff())
    if native:
        print("\n-- subagents nativos v6 (.claude/agents/) --")
        print("\n".join(f.as_diff() for f in native))

    baseline = None if args.all else _frozen_errors_baseline()
    error_keys = {(f.agent_id, f.kind, f.value) for f in report.errors}
    if baseline is None:
        new_error_keys = error_keys
        frozen_note = "" if args.all else " (baseline indisponível — modo estrito)"
    else:
        new_error_keys = error_keys - baseline
        frozen_note = (
            f" — erros v5 congelados no baseline: {len(error_keys & baseline)} "
            f"(informativos; texto arquivado); erros NOVOS: {len(new_error_keys)}"
        )
    print(
        f"\nprompt_lint: {len(report.agents_scanned)} agentes v5 · "
        f"{len(discover_native_subagents())} subagents v6 · "
        f"{len(report.tokens)} tokens · "
        f"{len(report.errors) + len(native_errors)} erros · "
        f"{len(report.warnings)} avisos.{frozen_note}"
    )
    return 1 if (new_error_keys or native_errors) else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
