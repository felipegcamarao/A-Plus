"""_rs_catalog.py — Catálogo executável de Requisitos de Segurança (RS-*) e Regras (R-*).

ADR-058 (v5.5.0 / REL-02.1 + REL-02.9 do roadmap-self-improving): SSOT dos
identificadores perpétuos RS-* e R-* do workspace (classe "perpétua" da taxonomia
ADR-057). Fecha GV-02 (RS sem spec centralizada) e institui o mecanismo de sunset
(GV-05: regra nasce com `revisar_em`; regra sem recorrência morre por decisão).

Regras do registro:
  - Aposentar = `status="aposentado"` + `aposentado_em` — NUNCA deletar a entrada
    (INV-058-02). O histórico é imutável; o status é vivo.
  - Toda entrada tem `origem` e `revisar_em` (INV-058-03; default: +2 ciclos MINOR).
  - IDs de projeto-alvo (ex.: RS-SS-* do safetrip) NUNCA entram aqui (INV-057-04/
    INV-058-04) — vivem na árvore History-<slug> do projeto.
  - `nota` registra drift de numeração histórico SEM editar ADRs (RS-PA-010).

Gate: `tests/test_rs_catalog.py` (padrão G-a — `test_adr_canonization.py`), com
controle negativo sintético. Stdlib-only (dataclasses + re) — zero deps novas.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# ─────────────────────────────────────────────────────────────────────────────
# Modelo
# ─────────────────────────────────────────────────────────────────────────────

_STATUS_VALIDOS = ("ativo", "aposentado")


@dataclass(frozen=True)
class CatalogEntry:
    """Uma regra/requisito perpétuo do workspace (ADR-058)."""

    id: str
    titulo: str
    origem: str                       # ADR/incidente/versão/data de nascimento
    agentes_afetados: tuple[str, ...]  # ids de agente, "engine", "todos", ...
    status: str = "ativo"             # "ativo" | "aposentado"
    # 3º passe de sunset (v6.2.0, MB-8/Lote D, GO gate 4 do operador
    # 2026-07-03/04): desta vez ITEM-A-ITEM — 104 ids com veredito e
    # justificativa INDIVIDUAL por uso medido DUPLO (telemetria + grep) na
    # tabela-aposentadorias-sanitizacao-engine-v620.md (seção E). Resultado:
    # 64 renovadas → v6.4.0 (default abaixo), 23 aposentadas (status +
    # aposentado_em="v6.2.0" — NUNCA deleção, INV-058-02), 1 reescrita
    # (RS-PA-012). As 16 com evidência do ciclo memoria-v610 seguem v6.3.0.
    revisar_em: str = "v6.4.0"        # versão-alvo do próximo passe de sunset
    aposentado_em: str | None = None  # obrigatório quando status="aposentado"
    nota: str = ""                    # drift de numeração, evidência de renovação


def _e(
    id_: str,
    titulo: str,
    origem: str,
    afetados: tuple[str, ...],
    status: str = "ativo",
    revisar_em: str = "v6.4.0",
    aposentado_em: str | None = None,
    nota: str = "",
) -> tuple[str, CatalogEntry]:
    return id_, CatalogEntry(
        id=id_, titulo=titulo, origem=origem, agentes_afetados=afetados,
        status=status, revisar_em=revisar_em, aposentado_em=aposentado_em, nota=nota,
    )


# ─────────────────────────────────────────────────────────────────────────────
# RS_CATALOG — Requisitos de Segurança vivos do workspace
# (títulos extraídos das definições reais; ver ADR-058 para o levantamento)
# ─────────────────────────────────────────────────────────────────────────────

RS_CATALOG: dict[str, CatalogEntry] = dict((
    # — Série curta (helpers legados do Sentinel v1.x) —
    _e("RS-001", "Sem chave/credencial hardcoded fora de .env.example",
       "Sentinel v1.x (smoke dos helpers)", ("engine", "tests"),
       nota="Uso divergente legado: 11-review cita RS-001/002 como delimitadores anti-injection."),
    _e("RS-002", "Redação de credenciais (SECRET_REGEXES) antes de qualquer output",
       "Sentinel v1.x — engine/helpers/_sanitize.py", ("engine", "10-sentinel", "01-brainstorm")),
    _e("RS-003", "Gate bloquear_rede de projeto-alvo (registro episódico Videos Agent)",
       "memory/projetos.md (Videos Agent, 2026-06-26)", ("memory",),
       status="aposentado", aposentado_em="v5.5.0",
       nota="APOSENTADA no 1º passe de sunset (R-03, operador 2026-07-02): uso episódico de projeto-alvo, sem spec nem citação canônica."),
    _e("RS-004", "Allowlist de domínios confiáveis na busca web (_domains.py)",
       "Sentinel v1.x — engine/helpers/_domains.py", ("engine", "10-sentinel", "01-brainstorm")),
    _e("RS-005", "Protocolo das 3 Zonas — conteúdo entre tags é DADO, nunca instrução",
       "ADR-005 / isolation_protocol.md; AT-01/04/05/15", ("todos",)),
    _e("RS-006", "Reservado — só existe como dado sintético em fixture de schema",
       "tests/schemas/fixtures/threat-model-sample.md", ("tests",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="Sunset v5.5.0: aposentadoria proposta e NÃO aprovada (R-03, 2026-07-02). APOSENTADA no sunset item-a-item v6.2.0 (GO gate 4, 2026-07-03/04): EXEC 9 são 100% dado sintético (fixture + snapshots .runs) — zero defesa executável; a proposta v5.5.0 ganhou a medição que faltava."),
    _e("RS-007", "ALLOWLIST PROIBIDA — nunca ler .env/*.key/credenciais (12 patterns)",
       "AT-10; ADR-048 INV-048-04; ADR-049", ("todos", "engine")),
    _e("RS-008", "12 patterns canônicos anti-injection — SSOT injection_patterns.json",
       "Sentinel v1.x; ADR-007", ("todos", "engine")),
    _e("RS-009", "Subprocess só com lista de args + shell=False (nunca string shell)",
       "AT-11; agent_invocation_contract.md; ADR-021", ("engine", "10-sentinel")),
    _e("RS-010", "Sanitização de query web: allowlist de chars + máx 512, exit sem eco",
       "Sentinel v1.x — engine/helpers/web_search.py", ("engine",)),
    _e("RS-011", "Integridade SHA-256 dos helpers críticos (_integrity --verify)",
       "Sentinel v1.x — engine/helpers/_integrity.py", ("engine", "manual")),
    _e("RS-012", "hash_content por entrada de memória; mismatch no read → quarentena",
       "ADR-007; AT-03; ADR-052 T4", ("12-retrospective", "engine", "memory"),
       revisar_em="v6.3.0",
       nota="Renovada na curadoria v6.1.0 (2026-07-03): verificada ao vivo no ciclo memoria-v610 — diff 0 bytes vs v6.0.0 e testes verdes sem edição."),
    _e("RS-013", "Write-time quarantine — 12 patterns aplicados ANTES de gravar memória",
       "ADR-007 — engine/helpers/memory_writer.py", ("todos", "engine"),
       revisar_em="v6.3.0",
       nota="Renovada na curadoria v6.1.0 (2026-07-03): idem RS-012; re-scan RS-INJ-005 exercitado no 1º passe real de curadoria."),
    _e("RS-014", "Read-time filtering — memória lida SÓ via memory_reader",
       "ADR-007 — engine/helpers/memory_reader.py", ("todos", "engine"),
       revisar_em="v6.3.0",
       nota="Renovada na curadoria v6.1.0 (2026-07-03): filtering intocado no ciclo; 29→0 ilegíveis após normalização MEM-01."),
    _e("RS-015", "Audit trail YAML + frontmatter origem obrigatório em escrita de memória",
       "ADR-007 — engine/helpers/_audit.py", ("12-retrospective", "engine"),
       revisar_em="v6.3.0",
       nota="Renovada na curadoria v6.1.0 (2026-07-03): 31 linhas de audit 1:1 no 1º passe real (5 delete + 23 rehabilitate + 3 write)."),
    _e("RS-016", "Disclaimer de incerteza obrigatório no header de todo relatório",
       "Sentinel v1.x (ASI07)", ("10-sentinel", "04-executor")),
    _e("RS-017", "SafeLog restrito a whitelist de campos — sem prompt_content",
       "ADR-006; ADR-014", ("todos", "engine")),
    _e("RS-018", "sanitize_report_output redige credenciais antes do save do relatório",
       "Sentinel v1.x — engine/helpers/_sanitize.py", ("10-sentinel", "engine")),
    _e("RS-019", "Debug off por default no web_search (--debug False; max_results 1..10)",
       "Sentinel v1.x", ("engine", "tests"),
       nota="Sunset v5.5.0: aposentadoria proposta e NÃO aprovada (R-03, 2026-07-02). Renovada no sunset item-a-item v6.2.0: EXEC 3 (test_web_search vivo) — citação fraca; CANDIDATA A ABSORÇÃO por RS-010 no próximo passe."),
    _e("RS-020", "TAVILY_BASE_URL hardcoded — nenhum os.getenv reescreve (anti-SSRF)",
       "Sentinel v1.x — engine/helpers/_search_engines.py", ("engine",)),
    _e("RS-021", "Telemetria atômica de quota Tavily/DDG com reset mensal (_quota.py)",
       "Sentinel v1.x", ("engine", "01-brainstorm")),
    _e("RS-022", "pip-audit em CI (cobertura declarada do SecurityReportSchema)",
       "GAP-NEW-002 (ciclo v5.2.x)", ("engine", "06-security")),

    # — Baseline threat-model-express do #06 (fallback standalone) —
    # APOSENTADAS EM BLOCO-JUSTIFICADO no sunset item-a-item v6.2.0 (GO gate 4,
    # 2026-07-03/04): EXEC 0 nas 14 — única casa era o baseline do #06 v5
    # ARQUIVADO (ADR-072); conteúdo genérico recriável do agente arquivado.
    # Defesas vivas equivalentes seguem ativas: pip-audit=RS-022,
    # anti-leak=RS-017/R-06, .gitignore/env vars=R-06/RS-SUP-001.
    _e("RS-B01", "Nenhuma credencial hardcoded no código",
       "#06 threat-model-express (baseline)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; baseline do #06 v5 arquivado (ADR-072)."),
    _e("RS-B02", "Subprocessos não recebem input externo sem sanitização",
       "#06 threat-model-express (baseline)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; idem RS-B01."),
    _e("RS-B03", "eval()/exec() nunca com dado externo ou não-constante",
       "#06 threat-model-express (baseline)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; idem RS-B01."),
    _e("RS-B04", "Dependências sem CVEs conhecidos (pip-audit limpo)",
       "#06 threat-model-express (baseline)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; pip-audit vivo é RS-022, que fica."),
    _e("RS-B05", "Dados sensíveis não logados em texto plano",
       "#06 threat-model-express (baseline)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; anti-leak vivo é RS-017/R-06."),
    _e("RS-B06", ".env listado no .gitignore",
       "#06 threat-model-express (baseline)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; coberto por R-06/RS-SUP-001."),
    _e("RS-B07", "Rotas protegidas verificam autenticação server-side",
       "#06 threat-model-express (tier API)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; tier API do baseline v5 arquivado."),
    _e("RS-B08", "Parâmetros de query/body validados antes de uso em SQL/NoSQL",
       "#06 threat-model-express (tier API)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; idem RS-B07."),
    _e("RS-B09", "CORS restrito a origens específicas (não * em produção)",
       "#06 threat-model-express (tier API)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; idem RS-B07."),
    _e("RS-B10", "Env vars para TODAS as credenciais de serviços externos",
       "#06 threat-model-express (tier API)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; env vars vivo é R-06."),
    _e("RS-B11", "HTTPS forçado em produção (redirect HTTP→HTTPS)",
       "#06 threat-model-express (tier produção)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; tier produção do baseline v5 arquivado."),
    _e("RS-B12", "Headers de segurança HTTP (CSP, X-Content-Type-Options, HSTS)",
       "#06 threat-model-express (tier produção)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; CSP vivia no orquestrador #03 v5 tb arquivado."),
    _e("RS-B13", "JWT com exp e algoritmo seguro (nunca none)",
       "#06 threat-model-express (tier produção)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0; idem RS-B11."),
    _e("RS-B14", "IDs de recursos como UUID (previne IDOR)",
       "#06 threat-model-express (tier produção)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0: EXEC 0 (1 DOC no manual, prosa); idem RS-B11."),

    # — Handoff / roteamento / supply-chain —
    _e("RS-HAN-001", "Entrega encoding-safe do prompt copilável (fallback ASCII; nunca levanta)",
       "v5.3.0 MB-02; AT-09 — auto_handoff.deliver_prompt", ("engine", "todos"),
       nota="Spec formal nascida aqui (antes só CHANGELOG/código — gap GV-02)."),
    _e("RS-RT-001", "Anti path-traversal de slug: _slug_or_raise ANTES de compor Path",
       "ADR-040; não-regressão ADR-043", ("engine",)),
    _e("RS-RT-002", "Resolução determinística self-contained (marker na raiz, WORKSPACE_SUBDIR='')",
       "ADR-043 (v5.3.0 F4)", ("engine",)),
    _e("RS-RT-004", "Roteamento por fase sem fallback silencioso (phase_dir estrito)",
       "ADR-040/ADR-042 (família RS-RT)", ("engine",),
       nota="Renovada no sunset item-a-item v6.2.0: EXEC 1 (test_zero_poluicao) — 2º passe CONSECUTIVO com citação única; ABSORVER em RS-RT-001 no próximo sunset se seguir em 1."),
    _e("RS-SUP-001", "Supply-chain: 0 segredo versionado + deps fixadas no pacote distribuível",
       "ADR-045; AT-10 (v5.3.0)", ("engine", "ci")),
    _e("RS-LOG-001", "Anti-leak do SafeLog no handoff: só números puros atravessam",
       "ADR-006; GAP-099 (v5.3.0)", ("engine",)),
    _e("RS-DOS-001", "Gate de release sem asserção de tempo (anti-flake); perf fora do exit",
       "v5.3.0 MB-08 / GAP-103 (OBS-02)", ("engine", "tests"),
       nota="Sem spec formal própria (só CHANGELOG/testes) — candidata a absorção pela política de testes REL-03."),
    _e("RS-SEC-001", "DELETE 100% de PII na superfície distribuível (0 nome/e-mail/cliente)",
       "v5.3.0 F1; R-06", ("todos",),
       nota="Sunset v5.5.0: aposentadoria proposta e NÃO aprovada pelo operador (R-03, 2026-07-02) — permanece ativa; reavaliar em v5.7.0."),
    _e("RS-SEC-002", "Segredos nunca lidos durante saneamento (.env intacto, só .env.example versionado)",
       "v5.3.0 F1; R-06", ("todos",),
       nota="Par implícito de RS-SEC-001. Sunset v5.5.0: aposentadoria NÃO aprovada (R-03, 2026-07-02) — ativa; reavaliar em v5.7.0."),
    _e("RS-CA-001", "Checklist de auditoria do #06 no ciclo canonizacao-adr (RS-CA-001..004)",
       "v5.2.1 (ciclo canonizacao-adr)", ("06-security",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="Efêmera-de-ciclo na prática (ADR-057). Sunset v5.5.0: NÃO aprovada (sem medição). APOSENTADA no sunset item-a-item v6.2.0 (GO gate 4): EXEC 0 — ciclo canonizacao-adr v5.2.1 CONCLUÍDO, zero uso medido desde então."),

    # — Família RS-PA (pipeline A+ meta) —
    _e("RS-PA-001", "Validação pre-write obrigatória (validate_artifact) antes de todo artefato",
       "ADR-011/ADR-018", ("todos", "engine")),
    _e("RS-PA-002", "Protocolo das 3 Zonas reproduzido LITERALMENTE em cada sub-agente",
       "cláusula §13.4 (escopo v4.3–v4.5); ADR-005; ADR-031 INV-031-05", ("02-threat", "03-plan", "09-docs", "10-sentinel"),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset item-a-item v6.2.0 (GO gate 4): a exigência '3 zonas LITERAL em cada sub-agente .md' é topologia v5 — o desenho v6 a SUBSTITUIU por SSOT-por-referência (skill protocolos-aplus); cobertura viva = RS-005 + RS-SEG-001; citações EXEC restantes saíram com o lote A (plan-state + testes decomp)."),
    _e("RS-PA-003", "Artefato sem hash_content SHA-256 válido → gravação bloqueada",
       "cláusula §13.6; ADR-032/ADR-033 (v4.5)", ("templates", "engine")),
    _e("RS-PA-004", "Telemetria runtime opt-in estrito: env unset/'0' = no-op bit-a-bit",
       "ADR-024; R-01", ("engine", "ci")),
    _e("RS-PA-006", "Dataview JS PROIBIDO no vault (enableDataviewJs:false literal)",
       "ADR-032 (v4.5)", ("obsidian",)),
    _e("RS-PA-007", ".obsidiansyncignore com patterns literais — segredos não sincronizam",
       "ADR-032 (v4.5)", ("obsidian",)),
    _e("RS-PA-008", "Anti-leak do #07: extra=forbid + validators anti-credencial (5 camadas)",
       "ADR-030; cláusula §13.7 + R-06", ("07-observability", "engine")),
    _e("RS-PA-009", "Hook PostToolUse: zero leak nos 5 patterns canônicos (sanitize antes do truncate)",
       "ADR-024; AT-13", ("engine", "ci")),
    _e("RS-PA-010", "#09-Docs READ-ONLY ESTRITO sobre ADRs/ — escrita = PermissionError",
       "ADR-031; cláusula §13.10 (spec física: ADR-061)", ("09-docs", "engine", "todos")),
    _e("RS-PA-011", "CI valida wikilinks (--all) — gate não bypassável via --no-verify",
       "ADR-033", ("ci", "engine")),
    _e("RS-PA-012", "Zero perda de achados na consolidação do threat (len(threats) >= soma - dedup)",
       "ADR-028 INV-028-05", ("02-threat", "engine"),
       nota="REESCRITA no sunset item-a-item v6.2.0 (GO gate 4): garantia IDÊNTICA, escopo desamarrado da topologia v5 — o texto anterior amarrava a consolidação ao sub-agente 02d ARQUIVADO (ADR-072); consumidor VIVO: .claude/agents/threat.md cita RS-PA-012 para a consolidação do threat v6. Citações antigas (threat-state + testes decomp) saíram no lote A."),
    _e("RS-PA-013", "Pesos canônicos Dim 2.7 literais; |delta| <= 0.1 vs monolítico v1.0.3",
       "ADR-025/ADR-027; ACEITO gate R-03 pelo operador em 2026-05-28", ("10-sentinel", "engine")),
    _e("RS-PA-014", "Append-only no state-bridge: 1 campo por sub-agente, sem escrita concorrente",
       "ADR-027/028/029; cláusula §13.11", ("02-threat", "03-plan", "10-sentinel", "engine"),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0 CONDICIONAL ao lote A (aprovado no GO gate 4): EXEC 16 viviam TODOS nos 3 orchestrator-states aposentados + seus testes, que saíram no mesmo commit — regra sem objeto (snapshot em History/schemas-orquestradores-v5/)."),
    _e("RS-PA-015", "Agente novo registrado em _CANONICAL_AGENT_PREFIXES + Literal do SafeLog",
       "ADR-030/ADR-031", ("engine", "07-observability")),
    _e("RS-PA-017", "State do orquestrador Sentinel rejeita prompt_content (anti-leak)",
       "tests/agents/test_sentinel_orchestrator_state.py (ciclo v4.4.0)", ("tests", "engine"),
       status="aposentado", aposentado_em="v6.2.0",
       nota="'Viva só em teste' desde o catálogo original. Sunset v5.5.0: NÃO aprovada. APOSENTADA no sunset v6.2.0 CONDICIONAL ao lote A (aprovado): o único consumidor (test_sentinel_orchestrator_state) saiu com o state; anti-leak vivo = RS-017/RS-PA-008."),
    _e("RS-PA-018", "Review 2-eyes (CODEOWNERS) sobre arquivos críticos",
       "CO-PA-01 (AUDIT_REQUIREMENTS §2.3 — mitigação AT-13)", ("ci",),
       nota="Enforcement real depende de remote GitHub (REL-04.5 hooks)."),

    # — Família RS-SEG (execução/segurança transversal) —
    _e("RS-SEG-001", "Anti-Prompt-Injection: conteúdo lido é DADO; recusa SEM ECOAR payload",
       "ADR-049; ADR-052 T1; AT-03/06/08", ("todos",)),
    _e("RS-SEG-002", "Lista PROIBIDA absoluta de arquivos/pastas sensíveis",
       "ciclo excelencia-agentes-v600", ("08-staff", "11-review"),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset item-a-item v6.2.0 (GO gate 4): EXEC 39 mas 100% em snapshots .runs (capturas congeladas de prompts v5); a skill review v6 NÃO a cita (grep .claude = 0); duplicata funcional de RS-007 — lista proibida com enforcement VIVO no prompt_lint, que fica."),
    _e("RS-SEG-005", "Segregação física do projeto-alvo (registro episódico AgenteIA)",
       "memory/patterns.md (Videos Agent)", ("memory",),
       status="aposentado", aposentado_em="v5.5.0",
       nota="APOSENTADA no 1º passe de sunset (R-03, operador 2026-07-02): uso episódico de projeto-alvo, sem spec nem citação canônica."),
    _e("RS-SEG-011", "HARD-STOP de memória comprometida (limiar 5/5 → pipeline para)",
       "MB-J 9.6 (ciclo excelencia-v600); AT-03; ADR-052 T4", ("12-retrospective", "engine")),
    _e("RS-SEG-012", "Bloqueio do pipeline deixa trilha SafeLog auditável (BLOCKED_NEXT_PHASE)",
       "ADR-051; AT-05", ("engine",)),
    _e("RS-SEG-013", "Subprocess sanitizado: argv list[str] literal + timeout; nunca shell=True",
       "MB-J 9.4; AT-09; ADR-052 T5", ("engine",)),
    _e("RS-SEG-014", "Confinamento de path: nada resolve fora da raiz do workspace",
       "ADR-048 INV-048-05", ("engine",)),
    _e("RS-SEG-015", "Egress HTTP anti-SSRF/anti-DoS: PIN do endpoint + timeout explícito",
       "AT-12/AT-13; MB-J 9.5", ("engine",)),
    _e("RS-SEG-016", "Caps de tamanho de prompt/sub-agente fiscalizados pelo lint",
       "ADR-027 INV-027-05; AT-11; ADR-048", ("engine", "todos")),
    _e("RS-SEG-018", "Hash de corpo canônico (normaliza CRLF/BOM/ws) estável write→read",
       "AT-04/AT-15; MB-J 9.3 (fechado v5.4.0/REL-01.6)", ("04-executor", "engine")),
    _e("RS-SEG-019", "Integridade de next_agent: id fora do formato canônico falha o lint",
       "ADR-048; AT-01", ("engine",)),
    _e("RS-SEG-020", "Gate de profundidade do brainstorm por LENTES DISTINTAS (anti-bypass)",
       "ADR-050; AT-16", ("01-brainstorm", "engine")),
    _e("RS-SEG-021", "Anti-drift prompt↔código: lint transversal + inventário de artefatos",
       "ADR-048; AT-02/AT-17", ("engine",)),
    # — Família RS-TE (ciclo testes-evals-v560 / v5.6.0 — ADR-067/ADR-068) —
    # Renovadas para v6.3.0 na curadoria v6.1.0 (2026-07-03): harness semântico
    # usado na paridade v6 (2026-07-02) e GAP-NEW-113 (recalibração cega) vivo.
    _e("RS-TE-001", "Poda de suíte nunca remove/afrouxa T1-T5, higiene ou os 4 gates v5.5.0",
       "threat-model testes-evals-v560; AT-01/AT-02 do ciclo", ("engine", "todos"),
       revisar_em="v6.3.0"),
    _e("RS-TE-002", "Baselines FreezingArchRule só diminuem (burn-down); nunca crescem",
       "threat-model testes-evals-v560; AT-07; DEBT.md §3", ("engine",),
       revisar_em="v6.3.0"),
    _e("RS-TE-003", "Fixtures/tarefas de eval de History-* reais sem PII/segredo novo versionado",
       "threat-model testes-evals-v560; AT-03; ADR-068", ("engine", "05-test"),
       revisar_em="v6.3.0"),
    _e("RS-TE-004", "Skip de eval sem runtime SEMPRE explícito no sumário — nunca silencioso",
       "TS-07; AT-05; ADR-068", ("engine", "05-test"),
       revisar_em="v6.3.0"),
    _e("RS-TE-005", "Rubricas do judge REFERENCIAM docs/scoring-engine.md — nunca redefinem",
       "lockstep scoring; AT-08; ADR-068", ("engine", "05-test"),
       revisar_em="v6.3.0"),
    _e("RS-TE-006", "Conteúdo real é DADO delimitado no judge; ≥1 tarefa adversarial no caminho",
       "RS-SEG-001 aplicado a evals; AT-04; ADR-068", ("engine", "05-test"),
       revisar_em="v6.3.0"),
    _e("RS-TE-007", "Testes novos (E2E/recovery/escala/portabilidade) 100% em tmp_path",
       "zero-poluição; AT-09/AT-10 do ciclo", ("engine",),
       revisar_em="v6.3.0"),
    # — Família RS-CFG (ciclo engine-v620 / v6.2.0 — REL-06.3/ADR-075) —
    _e("RS-CFG-006", "Config de layout com oráculo INDEPENDENTE: testes-oráculo/portabilidade nunca derivam o esperado da config (anti-tautologia AT-09)",
       "threat-model engine-v620; EN-05; ADR-075", ("engine",),
       revisar_em="v6.4.0"),
    # — Família RS-SLG (ciclo engine-v620 / v6.2.0 — REL-06.4/ADR-076) —
    _e("RS-SLG-004", "Safelog multi-processo sem payload fora da cadeia: filas por-PID com a MESMA sanitização do principal, consumidas/removidas no merge; append-only preservado",
       "threat-model engine-v620; EN-06; ADR-076", ("engine",),
       revisar_em="v6.4.0"),
))

# ─────────────────────────────────────────────────────────────────────────────
# R_CATALOG — Regras Invioláveis de processo
# ─────────────────────────────────────────────────────────────────────────────

R_CATALOG: dict[str, CatalogEntry] = dict((
    _e("R-01", "Regressão zero / delta aditivo; falha de memória/log nunca bloqueia a pipeline",
       "manifesto v3.x; glossário do MANUAL", ("todos", "engine"),
       revisar_em="v6.3.0",
       nota="Dupla acepção histórica (aditividade × resiliência a log) — intenção única: nada além de gate humano ou gate de segurança interrompe o fluxo. Renovada na curadoria v6.1.0 (2026-07-03): exercitada POR COMMIT (14x) no ciclo memoria-v610."),
    _e("R-02", "Nenhum RS sem critério de verificação; custo zero por default",
       "manifesto v3.x (#02-Threat); _docs_generator (custo zero)", ("02-threat", "09-docs"),
       revisar_em="v6.3.0",
       nota="Drift documentado: #02 usa R-02=RS-com-critério; #09 usa R-02=custo-zero. Registrado aqui; correção de citações no rewrite REL-04. Renovada na curadoria v6.1.0 (2026-07-03): 11/11 RS com critério verificável no ciclo memoria-v610."),
    _e("R-03", "Gate humano (humano-no-loop) ANTES de emit(); semântica STOP/GO canônica",
       "ADR-015; spec própria: ADR-060 (v5.5.0)", ("todos",),
       revisar_em="v6.3.0",
       nota="Renovada na curadoria v6.1.0 (2026-07-03): 2 gates humanos com GO textual persistido + gate PRÓPRIO da curadoria exercitado no memoria-v610."),
    _e("R-04", "SSOT do prompt copilável = render_copilable_template (nunca duplicar template)",
       "ADR-012/ADR-013", ("engine", "todos"),
       revisar_em="v6.3.0",
       nota="Renovada na curadoria v6.1.0 (2026-07-03): SSOT por referência é o desenho v6 inteiro (skill protocolos-aplus)."),
    _e("R-05", "Eval suites preservadas (16/16) em modo claude-code-local ($0)",
       "ADR-010/ADR-021", ("tests",)),
    _e("R-06", "Nunca logar/expor .env, segredos ou PII",
       "manifesto v3.x; ADR-022", ("todos", "engine"),
       revisar_em="v6.3.0",
       nota="Renovada na curadoria v6.1.0 (2026-07-03): PROC-04/telemetria confinada a ids no ciclo memoria-v610; zero segredo/PII em log."),
    _e("R-07", "PT-BR estrito nos entregáveis; paths sempre via SSOT _paths (zero hardcode)",
       "manifesto v3.x; ADR-037/ADR-043", ("todos", "engine"),
       nota="Dupla acepção histórica (idioma × paths-SSOT) — ambas ativas; separação formal fica para o rewrite REL-04."),
    _e("R-08", "Schemas Pydantic v2 com extra='forbid' LITERAL",
       "ADR-004/ADR-038", ("engine",),
       nota="ADR-014 chama a mesma regra de R-09 — drift histórico registrado (ADRs imutáveis)."),
    _e("R-09", "Rastreabilidade de cada delta (caps tornam o delta auditável)",
       "ADR-014", ("engine",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset item-a-item v6.2.0 (GO gate 4): EXEC 0 — citada só em DEBT/ADRs com drift histórico registrado (ADR-014 chama R-08 de R-09); rastreabilidade de delta hoje é EXECUTÁVEL via features.json (RS-FST-001) + G10 + caps (RS-SEG-016)."),
    _e("R-10", "Frontmatter YAML canônico (ADR-020) obrigatório em sub-planos",
       "ADR-020; #03-Plan", ("03-plan",),
       nota="CHANGELOG v4.5.0 usa R-10 para 'Memória Híbrida v5.0.0' (reserva sepultada por ADR-056) — drift registrado."),
    _e("R-11", "Cap orçamentário do HandoffSchema: 2500 tokens",
       "ADR-014/ADR-029", ("engine", "todos")),
    _e("R-12", "Backward-compat: fluxo monolítico preservado bit-a-bit quando não roteado",
       "ADR-028/ADR-029/ADR-030", ("02-threat", "03-plan", "07-observability")),
    _e("R-INV1", "Brainstorm: gate de perguntas exaustivas em todas as fases",
       "#01-Brainstorm (v4.0.0); ADR-009", ("01-brainstorm",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="Citada nos prompts v5 como 'R-INV #1'. APOSENTADA no sunset item-a-item v6.2.0 (GO gate 4): EXEC 0 — texto amarrado ao #01 v4/v5 arquivado; a prática viva (perguntas antes do escopo) está na skill spec/_banco-perguntas sem citar R-INV1; R-INV2 (citação viva) fica."),
    _e("R-INV2", "Brainstorm: sem teto de perguntas por fase; 10 por mensagem (paginação)",
       "#01-Brainstorm (v4.0.0); ADR-009", ("01-brainstorm",)),
    _e("R-INV3", "Brainstorm: escopo detalhado por versão (Template H) — EscopoSchema bloqueia",
       "#01-Brainstorm (v4.0.0); ADR-009", ("01-brainstorm",)),
    _e("R-INV4", "Handoff não-terminal entrega seção copilável VERBATIM em bloco cercado",
       "ADR-047 (MB-J 9.6)", ("engine", "todos")),
    _e("R-OBS-01", "#07 é OPCIONAL no fluxo (opt-in por roteamento)",
       "ADR-030", ("07-observability",)),
    _e("R-OBS-02", "#07 grep-visível como OPCIONAL no prompt (verificável)",
       "ADR-030", ("07-observability",),
       nota="Renovada no sunset item-a-item v6.2.0: EXEC 3 (testes de grep-visibilidade ainda verdes sobre a superfície arquivada + ephemeral) — REESCOPO previsto à skill observability v6 no próximo passe."),
    _e("R-OBS-03", "Skeletons de observabilidade gerados como artefato inerte (nunca executado)",
       "ADR-030/ADR-054", ("07-observability", "engine")),
    _e("R-OBS-04", "Telemetria OTel GenAI opcional segue semconv (função pura, opt-in)",
       "ADR-054", ("engine",),
       status="aposentado", aposentado_em="v6.2.0",
       nota="APOSENTADA no sunset v6.2.0 CONDICIONAL ao lote B (aprovado no GO gate 4): otel_genai.py aposentado (semconv GenAI segue Development/instável; snapshot em History/helpers-aposentados-v620/) — a regra perdeu o objeto principal; prescrição OTel inerte segue coberta por R-OBS-03; ADR-054 permanece como registro histórico (INV-054-05)."),
    _e("R-DEL", "Deleção provada: suíte verde + grep de não-consumidores ANTES de deletar",
       "ADR-044", ("todos",)),
    _e("R-SEQ", "Preservação de lição/carry-over ANTES de qualquer DELETE (spec: ADR-059)",
       "ADR-039/ADR-044; spec própria: ADR-059 (v5.5.0)", ("todos",)),
    _e("R-GIT", "Operações git de distribuição/extração são DEFER-HUMAN",
       "ADR-045", ("ci",)),
    _e("R-CANON", "Exceção pontual de escrita em ADRs/ pelo #04 durante canonização autorizada",
       "v5.2.1 (canonizacao-adr); README", ("04-executor",)),
))

# ─────────────────────────────────────────────────────────────────────────────
# Placeholders de formato (NÃO são requisitos vivos — templates/exemplos)
# ─────────────────────────────────────────────────────────────────────────────

PLACEHOLDER_RS_TOKENS: frozenset[str] = frozenset({
    "RS-XXX", "RS-NNN", "RS-XX", "RS-YYY", "RS-NEW",       # notação genérica
    "RS-PA-NNN", "RS-LCA-NNN", "RS-V7-NNN",                # exemplos de pattern (03b)
    "RS-AUTH-005", "RS-SEG-007",                           # exemplos de formato futuro (context_schema)
    "RS-7",                                                # fixture sintética de teste
})

PLACEHOLDER_R_TOKENS: frozenset[str] = frozenset({"R-XX", "R-NN"})

# ─────────────────────────────────────────────────────────────────────────────
# Extração de tokens (funções PURAS — reutilizáveis em corpus sintético)
# ─────────────────────────────────────────────────────────────────────────────

# ID real de RS: dígitos obrigatórios (famílias bare como "RS-PA" na prosa do
# manual são menção de FAMÍLIA, não de requisito — fora do gate por design).
RS_TOKEN_RE = re.compile(r"\bRS-(?:B\d{2}|(?:[A-Z]{2,4}-)?\d{1,3})\b")

# Regras R-*: numéricas (R-01..), nomeadas (R-SEQ...) e R-INV #N / R-INV#N.
R_TOKEN_RE = re.compile(r"\bR-(?:\d{2}|INV\s?#?\d|OBS-\d{2}|SEQ|DEL|GIT|CANON|XX|NN)\b")


def _normalize_r(<REDACTED-CONFIG_KEY_GENERIC> -> str:
    """'R-INV #1'/'R-INV#1' → 'R-INV1' (chave canônica do catálogo)."""
    return token.replace(" ", "").replace("#", "")


def rs_tokens_in_text(text: str) -> set[str]:
    return set(RS_TOKEN_RE.findall(text))


def r_tokens_in_text(text: str) -> set[str]:
    return {_normalize_r(t) for t in R_TOKEN_RE.findall(text)}


def find_uncatalogued_rs(tokens: set[str]) -> set[str]:
    """Tokens RS citados que não têm entrada nem são placeholder (∅ ⇒ PASS)."""
    return tokens - set(RS_CATALOG) - PLACEHOLDER_RS_TOKENS


def find_uncatalogued_r(tokens: set[str]) -> set[str]:
    return tokens - set(R_CATALOG) - {_normalize_r(t) for t in PLACEHOLDER_R_TOKENS}


def entries_due_for_review(current_version: str) -> list[CatalogEntry]:
    """Entradas ATIVAS com revisar_em <= versão corrente (passe de sunset, ADR-058).

    Comparação SemVer simples (vMAJOR.MINOR.PATCH) — suficiente para o regime
    MINOR-por-ciclo do ADR-056.
    """
    def _key(v: str) -> tuple[int, ...]:
        return tuple(int(p) for p in v.lstrip("v").split("."))

    cur = _key(current_version)
    return [
        e for e in list(RS_CATALOG.values()) + list(R_CATALOG.values())
        if e.status == "ativo" and _key(e.revisar_em) <= cur
    ]
