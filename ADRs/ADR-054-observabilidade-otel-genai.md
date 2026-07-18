# ADR-054 — Observabilidade OTel-GenAI: telemetria completa + alias de nomes + spans gen_ai.* opcionais (MB-G)

**Status:** Aceito | **Data:** 2026-06-16 | **Ratificado:** 2026-06-15 ([REDACTED-NAME] — G03/R-INV-03-01) | **Pipeline:** A+ v6.0.0
**Refina:** ADR-006 (SafeLog anti-leak) · ADR-016 (observabilidade econômica `cost_usd`) · ADR-028 (skeleton OSS de observabilidade) · ADR-035 (renumeração linear 00→12) · **Migração:** [[ADR-036]] (atômica 2 camadas) · **Mesmo idioma de:** [[ADR-051]] (alias de leitura sem reescrever append-only)

> **Ratificado por [REDACTED-NAME] em 2026-06-15 (G03 / R-INV-03-01).** Reservado a priori
> (faixa ADR-048..055) e materializado pelo #04-Executor ao implementar o MB-G.
> Texto ratificado; `status=Aceito`.

---

## Contexto

A telemetria do SafeLog (ADR-006/ADR-016) tinha três lacunas que faziam a própria
observabilidade falhar o SLO que ela mesma documenta:

1. **`cost_usd` parcialmente nulo no path de BLOQUEIO.** O GAP-099/F3 (v5.3.0) já
   instrumentou `cost_usd` + `latency_ms` nos call-sites de `emit()` (sucesso,
   step `auto_handoff_emit`) e `emit_terminal()` (step `terminal_event`). Mas o
   branch `block_next_phase` de `emit()` — o evento de auditoria MAIS importante
   do pipeline (ADR-051) — gravava a entrada SafeLog SEM `latency_ms` nem
   `cost_usd` (latência 0, custo `None`). Resultado: o bloqueio entrava no
   denominador de `telemetry_completeness` como entrada INCOMPLETA, puxando o SLI
   para baixo justamente no evento que mais precisa de trilha.

2. **Nomes históricos de agente quebravam a leitura.** A renumeração linear
   ADR-035 (v5.0.0) trocou os números da cauda preservando a IDENTIDADE de cada
   agente (ex.: o retrospective era `08`, virou `12-retrospective`). Entradas de
   `safelog.jsonl` GRAVADAS antes da renumeração carregam os literais antigos
   (`08-retrospective`, `07-staff`, …) que NÃO pertencem mais a `AGENT_NAMES` →
   `read_safelog` as rejeitava como linhas corruptas, sumindo da agregação.

3. **Sem ponte para a OTel GenAI SemConv.** O `_observability_skeleton` (ADR-028)
   gera skeletons OSS genéricos (http.server/db.query), mas não havia mapeamento
   das entradas SafeLog para os atributos `gen_ai.*` da OpenTelemetry GenAI
   Semantic Conventions (que saiu de DRAFT em 2025-26).

E os SLOs de observabilidade viviam só em PROSA (docstring do `aggregate_run`:
"SLO-alvo >= 0.95"), sem SSOT executável (antipadrão F9).

## Decisão

**1. Telemetria completa em TODOS os call-sites de emit (7.1).** O branch
`block_next_phase` de `emit()` passa a popular `latency_ms` (cronômetro real desde
`_emit_start`, que já existia) e `cost_usd` (`_estimate_cost_usd(0, 0) = 0.0` —
honesto: o bloqueio ocorre ANTES de renderizar qualquer prompt). Anti-leak
preservado (ADR-006/R-06): só rótulo fixo + step fixo + números puros; NUNCA
`block_reason`. Os paths de sucesso/terminal já estavam instrumentados (GAP-099) —
esta release apenas FECHA o terceiro path. Net-zero para o path de gate
(`GateNotSatisfiedError` segue sem log — INV-051-06).

**2. Alias read-time de nomes históricos de agente (7.2).** Espelhando EXATAMENTE
o idioma do alias de `error_code` (ADR-051): `_LEGACY_AGENT_NAME_ALIASES` (SSOT
co-localizada com `AGENT_NAMES` em `safelog_schema.py`) mapeia os 6 literais
pré-ADR-035 → canônicos; `read_safelog` normaliza via `_apply_legacy_agent_name_alias`
ANTES de validar. O JSONL append-only NUNCA é reescrito (só a leitura em memória
é normalizada — invariante append-only do SafeLog). Entradas legadas voltam a
aparecer na agregação.

**3. Spans `gen_ai.*` OPCIONAIS (7.3).** Novo módulo-folha `helpers/otel_genai.py`
(stdlib-only, R-02 custo zero — NÃO importa `opentelemetry`/`anthropic`/`openai`;
mesmo regime do `_observability_skeleton`/R-OBS-03). Função PURA mapeia uma
`SafeLogEntry` → dict de atributos `gen_ai.*` da OTel GenAI SemConv
(`gen_ai.system`, `gen_ai.operation.name`, `gen_ai.usage.input_tokens`/`output_tokens`,
`gen_ai.request.model` opcional) + atributos `pipeline.*` (run/agent/phase/custo/latência).
São OPCIONAIS: nada no pipeline depende deles; o caller decide se emite. Anti-leak
por construção: só números + rótulos; nenhum `prompt_content`/`output_text`/`api_key`
(reusa a allowlist conceitual de ADR-006).

**4. SLOs formalizados como SSOT executável (7.4).** Constantes
`SLO_MAX_FAILURE_RATE = 0.02` e `SLO_MIN_TELEMETRY_COMPLETENESS = 0.95` +
`evaluate_slos(metrics)` puro em `safelog.py` — a prosa do SLO vira código testável
(anti-F9). `telemetry_completeness >= 0.95` é verificada num run sintético que
reproduz os call-sites já instrumentados.

**Migração atômica 2 camadas ([[ADR-036]]):**
- **Camada 1 (compat):** o alias de leitura é PURO/aditivo — entradas canônicas
  passam inalteradas; só os 6 literais legados são normalizados. Zero quebra.
- **Camada 2 (parte segura):** os emissores já gravam nomes canônicos (ADR-035);
  o JSONL legado permanece legível para sempre via alias. `otel_genai` é aditivo
  (módulo novo, opcional). Nenhum *default flip* arriscado — tudo é non-breaking.

Operacionaliza **RS-SEG-016** (telemetria).

## Alternativas

### Reescrever entradas legadas (nome/custo) no disco
- **Rejeitada:** viola a invariante append-only do SafeLog (ADR-006). Alias de
  LEITURA resolve sem mutar histórico (mesma decisão de ADR-051).

### Importar `opentelemetry-sdk` e emitir spans reais
- **Rejeitada (nesta release):** adiciona dependência pesada (R-02 custo zero) e a
  spec GenAI ainda estabilizava. Mapeamento opcional via dict puro entrega a ponte
  com zero dep; emissão real fica como carry-over quando a spec/infra exigir.

### Deixar o SLO só em prosa
- **Rejeitada:** F9 (prosa atrás do código). Constantes + `evaluate_slos` tornam o
  SLO verificável na suíte.

## Invariantes

- **INV-054-01** — TODO call-site de emit (`auto_handoff_emit`, `terminal_event`,
  `auto_handoff_blocked`) popula `cost_usd` (não-None) e `latency_ms`.
- **INV-054-02** — `read_safelog` normaliza os 6 nomes legados → canônicos sem
  reescrever o arquivo; entradas canônicas passam inalteradas.
- **INV-054-03** — todo valor de `_LEGACY_AGENT_NAME_ALIASES` ∈ `AGENT_NAMES`
  (alvos canônicos) e nenhuma CHAVE legada colide com um nome canônico atual.
- **INV-054-04** — `otel_genai` NÃO importa `opentelemetry`/`anthropic`/`openai`/
  `requests` e NUNCA emite campo proibido (ADR-006).
- **INV-054-05** — `gen_ai.usage.input_tokens`/`output_tokens` espelham
  `tokens_in`/`tokens_out` da entrada; spans são OPCIONAIS (nada depende deles).
- **INV-054-06** — `evaluate_slos` usa os limiares formalizados (≤2% / ≥95%) e o
  path de bloqueio instrumentado mantém `telemetry_completeness >= 0.95` num run
  representativo.

## Consequências positivas

- O evento de bloqueio deixa de degradar o SLI de completude — telemetria completa
  no path mais crítico.
- JSONL histórico pré-ADR-035 volta a agregar; nenhuma linha "corrupta" espúria.
- Ponte opcional e barata para a OTel GenAI SemConv, sem dependência nova.
- SLO sai da prosa para o código (verificável a cada gate).

## Consequências negativas

- Duplicação alias↔taxonomia mantida (alias de nome espelha `AGENT_NAMES`, travado
  por teste) — mesmo trade-off do ADR-051.
- `otel_genai` é mapeamento opcional, não emissão real de spans — a integração com
  um collector OTel fica como carry-over v6.x.

## Critério de revisão

Reavaliar ao integrar um SDK OTel real (emissão de spans, não só mapeamento) ou se
a GenAI SemConv mudar nomes de atributos — sempre mantendo o mapeamento e o alias
em lockstep com a SSOT (`AGENT_NAMES`).

---

*ADR materializado por `04-Executor-Agent` ao implementar o MB-G (Pipeline A+ v6.0.0). Status `Aceito` — ratificado por [REDACTED-NAME] em 2026-06-15 (G03 fechado).*
