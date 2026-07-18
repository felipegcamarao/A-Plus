# ADR-075 — Config única de layout: `engine/config.py` importável, consumida por `_paths` e testes, com oráculo independente

**Status:** Aceito | **Data:** 2026-07-03 | **Pipeline:** A+ v6.2.0 (REL-06.3 do roadmap-self-improving, ciclo `engine-v620`, bloco MB-2)
**Relaciona:** [[ADR-040]] (SSOT do roteamento por projeto/fase — as tabelas parametrizadas aqui), [[ADR-043]] (marker self-contained — a âncora que esta config NÃO pode quebrar, K-03), [[ADR-069]] (coexistência 13 fases v5 / 7 fases v6 — as duas tabelas migram juntas), [[ADR-072]] (arquivamento de `agents/` — o layout do arquivo vira constante), [[ADR-067]] (suíte dinâmica derivada de SSOT — os consumidores de teste)

> Fecha **EN-05** (edição dupla de layout): `PHASE_LABELS`/`PHASE_LABELS_V6`
> hardcoded em `helpers/_paths.py`, o prefixo `History-` DUPLICADO em
> `helpers/_zero_poluicao.py` e o layout do arquivamento de `agents/` migram
> para **uma** config importável — renomear uma fase passa a ser edição de UMA
> linha, propagada a resolvers, gates e testes sem edição dupla.

---

## Contexto

- O vocabulário de layout do workspace vivia espalhado: `PHASE_LABELS` (13),
  `PHASE_LABELS_V6` (7) e o mapa auxiliar `_V6_PHASE_TO_LABEL` em `_paths.py`;
  o prefixo `History-` definido DUAS vezes (`_paths.project_history_dir` via
  f-string e `_zero_poluicao.HISTORY_PREFIX`); o destino do arquivamento de
  `agents/` (`History/agents-v5.3.0`) inline em `agents_dir()`.
- Renomear uma fase (ou o prefixo de histórico) exigia caça a literais em N
  arquivos — exatamente a classe de drift que o REL-06 ataca (EN-05). O mapa
  `_V6_PHASE_TO_LABEL` era uma SEGUNDA tabela mantida à mão em lockstep com
  `PHASE_LABELS_V6`.
- Risco conhecido da solução (**RS-CFG-006 / AT-09**): se a config vira a fonte
  do esperado TAMBÉM nos testes, o teste degenera em tautologia (config errada
  ⇒ teste "verde"). O desenho precisa de oráculo independente.

## Decisão

1. **Config é código:** nasce `engine/config.py`, módulo stdlib-only importável,
   ÚNICA definição de `PHASE_LABELS`, `PHASE_LABELS_V6`, `HISTORY_PREFIX` e
   `AGENTS_ARCHIVE_SEGMENTS`, com **validação estrutural por import**
   (`_validate()` — config inválida falha alto no import, zero parser novo).
2. **Consumo em tempo de chamada:** os resolvers de `_paths` e o gate
   `_zero_poluicao` leem os atributos da config NO MOMENTO DA CHAMADA (acesso
   por atributo de módulo, não cópia em import) — mudar a config propaga sem
   edição dupla, e é ASSIM que o teste de renomeação prova o aceite. `_paths`
   mantém aliases módulo-nível (`PHASE_LABELS = config.PHASE_LABELS`…) como
   camada de compat de import para os consumidores históricos (mesmo objeto —
   identidade garantida por teste).
3. **Derivação em vez de segunda tabela:** o mapa nome-curto→id v6 deixa de ser
   tabela mantida à mão e vira `config.v6_short_name_to_id()`, DERIVADO de
   `PHASE_LABELS_V6` em tempo de chamada.
4. **K-03 preservado:** `_paths` localiza `engine/config.py` RELATIVO a
   `__file__` (mesmo idioma do bootstrap de `schemas`), sem env var, cwd ou path
   absoluto — o marker ([[ADR-043]]) segue como única âncora e a portabilidade
   nos 3 layouts hostis (REL-03.8) segue verde sem edição.
5. **Anti-tautologia (RS-CFG-006):** os testes-oráculo que PINAM os valores de
   produção (`tests/helpers/test_paths.py::_EXPECTED_PHASE_LABELS`,
   `tests/test_paths_v6.py`) permanecem com literais hardcoded — NÃO derivam da
   config; o teste de portabilidade REL-03.8 permanece o oráculo que não lê a
   config. O teste de renomeação novo usa layout hostil em `tmp_path` com
   esperado literal no próprio teste.

## Alternativas rejeitadas

### Variáveis de ambiente (`PIPELINE_PHASE_LABELS=...`)

- Quebra o self-contained (K-03): o layout passaria a depender de estado de
  ambiente invisível ao diff/git — irreproduzível entre sessões e hostil ao
  critério de auditabilidade (RS-012..015 vivem de texto versionado).

### TOML/JSON (`layout.toml`)

- Parser novo + camada de validação extra sem caso de uso: não existe demanda
  de edição de layout SEM código (quem renomeia fase edita o repo e roda a
  suíte). `.py` importável valida no import, no mesmo idioma do `_paths`
  self-contained — critério do escopo D-04/L3 da fase plan.

## Invariantes

- **INV-075-01** — `engine/config.py` é a ÚNICA definição executável de
  `PHASE_LABELS`, `PHASE_LABELS_V6`, do prefixo `History-` e do layout do
  arquivamento de `agents/`; qualquer literal duplicado fora dela é regressão
  (guard executável em `tests/test_layout_config.py`).
- **INV-075-02** — o oráculo do layout é INDEPENDENTE da config: os testes que
  pinam valores de produção usam literais próprios e o teste de portabilidade
  REL-03.8 não lê a config (RS-CFG-006 — mudar a config NUNCA muda o esperado
  desses testes automaticamente).
- **INV-075-03** — a config permanece stdlib-only e importável relativo a
  `__file__` (K-03/[[ADR-043]]): nenhuma dependência nova, env var ou I/O de
  filesystem entra neste módulo.

## Consequências

**Positivas:** renomear fase/prefixo = 1 edição na config, propagada a
resolvers, scaffold, gate de zero-poluição e testes dinâmicos ([[ADR-067]]);
morre a segunda tabela `_V6_PHASE_TO_LABEL` (derivação); o prefixo `History-`
volta a ter UMA definição; o aceite REL-06.3 vira teste permanente (grep de
duplicação executável).

**Negativas:** mais um módulo top-level no engine (`config.py`) e uma
indireção de leitura nos resolvers (acesso por atributo em vez de literal) —
custo aceito pela eliminação da edição dupla; consumidores que copiarem os
dicts em import-time não veem mutação dinâmica (por isso a norma de consumo em
tempo de chamada está no docstring da config).

## Rollback

Reverter o commit do bloco MB-2 (a config e os repoints são um diff atômico);
os valores de layout voltam aos literais de `_paths`/`_zero_poluicao` sem perda
de comportamento — os alvos de path são bit-idênticos antes/depois.

## Critério de revisão

Se um caso de uso REAL de edição de layout sem código surgir (medido, não
especulado), a decisão py-vs-toml reabre em ADR novo citando o caso; recalibrar
o ESCOPO da config (extrair mais literais, ex.: nomes de pastas top-level)
exige demonstrar duplicação ou renomeação real, nunca parametrização
especulativa (YAGNI — mesmo critério D-04/L3 que decidiu este formato).

---

*ADR canonizado no ciclo `engine-v620` (v6.2.0, REL-06.3 — MB-2), com a
sentinela do gate G-a migrada no mesmo commit (histórico 050→060→070→074→075→
próximo id livre).*
