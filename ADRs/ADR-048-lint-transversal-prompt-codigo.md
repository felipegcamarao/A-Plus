# ADR-048 — Lint transversal prompt↔código (MB-A)

**Status:** Aceito | **Data:** 2026-06-14 | **Ratificado:** 2026-06-15 ([REDACTED-NAME] — G03/R-INV-03-01) | **Pipeline:** A+ v6.0.0
**Relaciona:** [[ADR-027]] (cap de tamanho de agente — o lint fiscaliza o cap) · [[ADR-036]] (migração atômica 2 camadas — drifts catalogados são corrigidos nos blocos seguintes sob esta disciplina)

> **Ratificado por [REDACTED-NAME] em 2026-06-15 (G03 / R-INV-03-01).** Reservado a priori
> pela faixa ADR-048..055 (#03-Plan) e materializado pelo #04-Executor ao implementar
> o MB-A (disciplina anti-F9 de canonização — GAP-NEW-096). Texto Nygard ratificado;
> `status=Aceito`.

---

## Contexto

Os prompts dos 13 agentes referenciam artefatos, paths, schemas, enums, versões,
rótulos de fase e `next_agent` que **driftam** do código real (classes sistêmicas
T1/T2):

- `#05` referencia `test-report` em forma divergente; `#08`/`#09`/`#12` usam o alias
  `staff-review-report` em vez do nome roteado canônico (`relatorio-staff-{slug}.md` /
  `staff-review-{slug}.md`);
- `#00-Brief` declara o enum `tipo_projeto` com `Ferramenta Interna`/`Outro`,
  divergente do `ContextSchema.TipoProjeto` (`FerramentaInterna`/`AgenteIA`);
- `next_agent`/`previous_agent` aparecem em formatos inconsistentes
  (`01-brainstorm-agent`, `10-Sentinel-Agent (#10)`, `06-security-auditor`) vs o id
  canônico `NN-nome` usado por `auto_handoff`/`PHASE_LABELS`;
- a `version` do frontmatter diverge da `version` do bloco de metadados HTML no
  mesmo arquivo (F9 intra-arquivo: `#04`, `#08`, `#11`).

Sem uma rede de regressão, cada correção pontual re-drifta (antipadrão F9
generalizado — decisão/referência/estado atrás da SSOT).

## Decisão

Adicionar `engine/helpers/prompt_lint.py` — um lint que **coleta** os 7 tipos de
token referenciável de cada agente (nome de artefato, path, versão-SSOT, rótulo de
fase, wikilink, enum `tipo_projeto`, `next_agent`) e os **resolve** contra a SSOT
real (schemas Pydantic, `_paths`, `ADRs/`, disco), **falhando com diff explícito**
em divergência. É **aditivo** à suíte (R-01) e precede todos os demais blocos
(*lint-first*): é a rede de segurança que protege MB-B..MB-I.

Operacionaliza **RS-SEG-021** (AT-02/AT-17 — drift prompt↔código), **RS-SEG-019**
(AT-01 — integridade de `next_agent`), **RS-SEG-014** (confinamento de path na
fronteira) e **RS-007** (allowlist proibida: nenhum agente LÊ `.env`/`.key`/`.pem`/
`credentials`/`secrets`).

A integração à suíte segue o idioma de baseline já estabelecido
(`_validate_wikilinks --scope=new` EXIT 0 vs `--all`): o gate falha em **drift
NOVO** além de um baseline documentado (`tests/fixtures/prompt_lint_baseline.json`),
enquanto os drifts catalogados são queimados nos blocos seguintes (MB-E/MB-J/
ADR-055) — o baseline só pode DIMINUIR.

## Alternativas

### ALT-2 — spec-driven (schema = SSOT; gerador prompt-casa-schema)
- **Verdito:** fase-2 opcional do MB-A (carry-over potencial v6.1). Mais robusto a
  longo prazo, porém maior custo; o lint resolve a regressão imediata com menos risco.

### Lint estrito (zero finding sobre agentes reais já)
- **Rejeitada para o MB-A:** exigiria corrigir TODOS os drifts (incl. breaking de
  enum/decomposição) dentro do MB-A, violando a sequência lint-first e a aditividade
  R-01. Detecção agora; correção nos blocos dedicados.

## Invariantes

- **INV-048-01** — o coletor extrai os 7 tipos de token dos 13 agentes sem exceção.
- **INV-048-02** — token não-resolvível produz `LintFinding` com diff (esperado×encontrado).
- **INV-048-03** — `next_agent` fora dos ids canônicos (`00-brief..12-retrospective`)
  falha como `error`; formato resolvível-mas-divergente é `warn`.
- **INV-048-04** — referência a segredo em contexto de LEITURA/USO falha (RS-007);
  mera citação de guardrail (SEC-002) não.
- **INV-048-05** — path que escapa da raiz do workspace falha (RS-SEG-014); `slug` é
  validado pela SSOT `slug_validator` (ADR-008) na fronteira.
- **INV-048-06** — o baseline de drift só DIMINUI (FreezingArchRule); drift NOVO falha o gate.

## Consequências positivas

- Mata T1/T2 num único lugar com regressão automática (aditivo, non-breaking).
- Torna auditável o conjunto de drifts conhecidos e força sua redução incremental.

## Consequências negativas

- Custo de manutenção do coletor de tokens à medida que os prompts evoluem.
- O baseline precisa ser revisado quando um drift catalogado é corrigido (encolhe).

## Critério de revisão

Reavaliar se novos tipos de token referenciável surgirem, se o baseline parar de
encolher por vários ciclos, ou se a ALT-2 (spec-driven) for promovida em v6.1.

---

*ADR materializado por `04-Executor-Agent` ao implementar o MB-A (Pipeline A+ v6.0.0). Status `Aceito` — ratificado por [REDACTED-NAME] em 2026-06-15 (G03 fechado).*
