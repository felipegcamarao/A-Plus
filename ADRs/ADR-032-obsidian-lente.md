# ADR-032 — Obsidian como camada de visualização (LENTE, não SSOT)

**Status:** Aceito | **Data:** 2026-05-28 | **Pipeline:** A+ v4.5.0 | **Aceito em:** 2026-05-29 (pós-Sentinel Audit #10, passo 14.8)
**Canonizado em:** v4.5.0 (Bloco 13 passo 13.7 — promovido com Status=Proposto; **flipado para Aceito no passo 14.8 após Audit #10 ratificado** — Dim 2.7=9.305, 2.7.4=9.5 — respeitando cronologia §13)
**Refina / Replica:** [[ADR-021]] (Claude Code primário — config re-clonável via git) · ADR-022 (`.env` canônico protegido)
**Esboço original:** `History/drafts/ADR-032-obsidian-lente-draft.md` (2026-05-28) — numeração planejada ADR-030, **renumerada para ADR-032** (DEC-PA-13.02, bump +2; slots ADR-030/031 ocupados por `agente-observability`/`agente-docs` no Bloco 13).

---

## Contexto

O plano `10-memoria-hibrida-v5-0-0` (escopo §3) classificou três abordagens para
navegação do conhecimento acumulado em `memory/*.md` + `ADRs/` +
`agents/` + planos de implementação:

1. **#1 — SSOT migrado para banco** (FTS5/SQLite) — alto custo, quebra auditabilidade `.md` + git.
2. **#2 — sem camada de navegação** — status quo; perde graph view, backlinks, queries.
3. **#3 — coexistência** (`.md` no disco permanece SSOT + Obsidian como lente read-mostly).

A abordagem **#3 foi escolhida mas não estava operacionalizada**. Sem ela, o
workspace perde: Graph View (descoberta visual de relações ADR↔RS↔WF),
Dataview (queries dinâmicas read-only sobre frontmatter), Templater (captura
assistida de artefatos canônicos), Backlinks (rastreabilidade reversa).

Risco oposto (Obsidian-SSOT) **quebraria a auditabilidade** `.md` + git +
`memory_writer` que sustenta R-01..R-08 da Pipeline A+. Plugins community
introduzem superfície de ataque (execução de JS arbitrário via Dataview JS;
sync mobile de `.env`).

Métrica de oportunidade (escopo §10.3):

- **M45-A** — captura assistida de artefato 30min → 5min (via Templater — [[ADR-033]] cadeia).
- **M45-B** — onboarding de novo membro da equipe ≤10min (Graph view + Dataview + docs).
- **M45-C** — subscore 2.7.4 (Meta-Harness Maturity) ≥9.5 no Audit #10.

---

## Decisão

Operacionalizar **Obsidian como camada de visualização read-mostly** sobre
`./`:

1. **`.obsidian/` versionado** (re-clonável via git — [[ADR-021]]): `app.json`,
   `appearance.json` (tema default), `core-plugins.json` habilitando 7 plugins
   core (graph, backlink, tag-pane, templates, outline, global-search, page-preview).
2. **Whitelist ESTRITA de 3 plugins community** — Dataview ≥0.5.67, Templater
   ≥2.0, Tag Wrangler — com **pinning de versão + audit SHA-256** em
   `.obsidian/community-plugins-checksums.json` (mitiga R-05). Outros plugins
   exigem ADR adicional.
3. **Dataview JS PROIBIDO** — `enableDataviewJs: false` + `enableInlineDataviewJs:
   false` LITERAL em `.obsidian/plugins/dataview/data.json` (RS-PA-006).
4. **`.obsidiansyncignore` LITERAL** na raiz — 6 patterns bloqueando sync mobile
   de `.env*` / `*.pem` / `*.key` / `credentials.json` / `secrets.*` /
   `engine/helpers/sentinel-memory/quota.json` (RS-PA-007).
5. **`memory_writer` permanece SSOT de escrita** — Templates do Bloco 10 apenas
   SUGEREM estrutura; gravação real em `memory/*.md` exige helper
   (cláusula §13.6 — fiscalizado por RS-PA-003 / [[ADR-033]]).

---

## Alternativas

### Obsidian como SSOT (banco do conhecimento dentro do vault)

- Graph/Dataview ganhariam escrita.
- **Rejeitado** porque (a) quebra auditabilidade `.md` + git + `memory_writer`
  (R-01..R-08); (b) torna o conhecimento refém de um app proprietário; (c)
  viola cláusula §6.4.1 do escopo.

### Sem `.obsidian/` versionado (cada developer configura local)

- Menos arquivos versionados.
- **Rejeitado** porque (a) perde reprodutibilidade de onboarding (M45-B); (b)
  cada clone teria graph/plugins divergentes; (c) [[ADR-021]] exige config
  re-clonável.

### Whitelist de plugins mais ampla (Smart Connections, Excalidraw, etc.)

- Mais recursos.
- **Rejeitado** porque (a) Smart Connections envia conteúdo a APIs externas
  (vazamento); (b) amplia superfície de ataque sem pinning viável; (c) viola
  cláusula §14 (fora do escopo) — qualquer adição exige ADR explícito.

---

## Invariantes

- **INV-032-01** — Obsidian é **LENTE**, não SSOT. O `.md` no disco permanece a
  fonte única de verdade (cláusula §13.6 + §6.4.1). Remover `.obsidian/` não
  perde nenhum dado canônico.
- **INV-032-02** — `memory_writer` é o **único escritor canônico** de
  `memory/*.md`. Templates SUGEREM; gravação real exige helper
  (RS-PA-003 fiscaliza adversarialmente — [[ADR-033]]).
- **INV-032-03** — Plugins community = **WHITELIST ESTRITA** (Dataview /
  Templater / Tag Wrangler). Adicionar qualquer outro requer ADR. Pinning
  SHA-256 em `community-plugins-checksums.json` detecta release malicioso (R-05).
- **INV-032-04** — **Dataview JS PROIBIDO** — `enableDataviewJs: false` LITERAL
  em `.obsidian/plugins/dataview/data.json` (RS-PA-006). Grep retorna ≥1 match.
- **INV-032-05** — `.obsidiansyncignore` LITERAL bloqueia `.env*` / `*.pem` /
  `*.key` / `credentials.json` / `secrets.*` / `quota.json` (RS-PA-007). Vault
  NUNCA sincroniza segredos via mobile.

---

## Consequências positivas

- Graph View + Dataview (DQL read-only) + Templater + Backlinks operacionais
  **sem alterar o SSOT** (`.md` + git + `memory_writer`).
- **M45-A** viável: captura assistida via Templater (Bloco 10).
- **M45-B** viável: onboarding ≤10min via `_DASHBOARD.md` (Bloco 11) +
  `docs/obsidian-setup.md`.
- **M45-C**: subscore 2.7.4 (Meta-Harness) prepara salto ≥9.5 (Audit #10).
- Degradação graciosa: GitHub renderiza os `.md` sem Obsidian (blocos Dataview
  viram código inerte) — backward-compat estrita (cláusula §13.10).

---

## Consequências negativas

- Overhead de onboarding ~5min (instalar Obsidian Desktop ≥1.5.0 + 3 plugins).
- Risco de plugin community comprometido — **mitigado** por pinning SHA-256
  (`community-plugins-checksums.json`) + re-verificação em updates.
- `.obsidiansyncignore` obrigatório — esquecer = vetor de vazamento (RS-PA-007),
  por isso é LITERAL e versionado.
- +1 pasta versionada (`.obsidian/`, ~6 arquivos JSON/Markdown pequenos);
  `workspace*.json` fica em `.gitignore` (estado UI local).

---

## Custo PD

- **Estimado:** 0.8-1.2 PD (sub-plano Bloco 09 / 09-obsidian-vault-config.md §estimativa).
- **Real (sessão única Opus 4.8 HÍBRIDO POLISH-DRIVEN):** parte do cohort v4.5.0
  Blocos 09-12 (multiplicador ~10× polish-driven; smokes de app Obsidian
  diferidos por limitação de harness file-based — ver carry-overs).

---

## Rollback

Em caso de regressão detectada por Audit Sentinel #10 (entropia da camada Obsidian):

1. **Rollback parcial (preferido):** manter `.obsidian/` mas desabilitar plugins
   community no `community-plugins.json` (lista vazia) — vault vira leitor `.md` puro.
2. **Rollback total:**
   - Remover `.obsidian/` + `.obsidiansyncignore` (zero impacto SSOT pois Obsidian
     é LENTE — INV-032-01).
   - Reverter as 2 linhas `.obsidian/workspace*.json` do `.gitignore`.
   - Remover seção MANUAL §18 (Camada Obsidian) + `docs/obsidian-setup.md`.
3. **Decisão fica registrada** em `CHANGELOG.md` + memória do operador.

---

## Critério de revisão

O ADR-032 é re-avaliado em **Audit Sentinel #10** (pós-v4.5.0):

- **Aprovado canonicamente** se:
  - `score_dim_2_7 ≥ 9.25` (meta v4.5.0).
  - `subscore_2_7_4 ≥ 9.5` (meta M45-C — Meta-Harness Maturity).
  - RS-PA-006 verde (grep `enableDataviewJs: false` retorna match LITERAL).
  - RS-PA-007 verde (smoke vault-dummy: 0 segredos sincronizados).
- **Re-revisão em 6 meses** (2026-11-28) ou se:
  - plugin da whitelist for descontinuado;
  - Obsidian Sync mobile entrar em beta com modelo de custo viável (re-avaliar `.obsidiansyncignore`).

---

*ADR promovido por: `04-Executor-Agent` em Bloco 13 passo 13.7 — Pipeline A+ Evolução v4.3.0–v4.5.0.*
*Ratificação operador: <operador> / 2026-05-29 aprovou PROMOÇÃO com **Status=Proposto** (AskUserQuestion — "Promover c/ Status=Proposto").*
*FLIP para **Aceito**: <operador> / 2026-05-29 ratificou no passo 14.8 após Sentinel Audit #10 verde (Dim 2.7=9.305 ≥9.25 · 2.7.4=9.5 ≥9.5), respeitando a cronologia §13 (gate R-03 / [[ADR-015]]).*
