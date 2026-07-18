# ADR-043 — Workspace self-contained: `A+ AGENTS` como workspace root (marker na raiz)

**Status:** Aceito | **Data:** 2026-06-02 | **Pipeline:** A+ v5.3.0 | **Canonizado em:** v5.3.0 (Bloco MB-10 — fonte = `implementation-log` do #04-Executor v5.3.0, MB-01/F4 ATÔMICO)
**Refina / Replica:** [[ADR-037]] (`_paths.py` SSOT — agora ancorada no marker da própria raiz) · [[ADR-034]] (taxonomia top-level — passa a resolver de root self-contained) · [[ADR-036]] (migração atômica 2-camadas — mecânica desta mudança) · **supersede o aspecto-marker de** `ADR-003` (marker lógico legado pré-v5.0.0, sem arquivo físico — substituído por este como âncora física)

---

## Contexto

Até a v5.2.1 o workspace dependia da pasta-pai: o `.workspace-marker.json` vivia
FORA do pacote (na pasta-pai) e `find_workspace_root()` subia a árvore até o pai;
por isso os resolvers de `_paths.py` compunham `find_workspace_root() / "A+ AGENTS" / …`
— o literal `"A+ AGENTS"` aparecia em **12 composições de Path** (linhas de resolver),
além dos fallbacks de `_validate_wikilinks.py` (2 pontos) e do discovery de `.env`
em `web_search.py`. Isso impedia a `A+ AGENTS` de ser um **pacote DISTRIBUÍVEL e
auto-contido** (meta v5.3.0). Markers ambíguos (o do pai + um marker inerte sob
`History/files/`) podiam tornar a resolução do root não-determinística (spoofing —
AT-01 do threat-model).

---

## Decisão

Tornar `A+ AGENTS` o **workspace root self-contained**:

1. Criar `.workspace-marker.json` na **RAIZ** de `A+ AGENTS`.
2. Remover o marker da pasta-pai (autorizado pelo `<operador>`, exceção pontual ao
   R-02, escopada a F4) e o marker inerte sob `History/files/`.
3. Parametrizar o segmento por uma constante `WORKSPACE_SUBDIR` + helper
   `_aplus_root()` (`find_workspace_root() / WORKSPACE_SUBDIR`). Com o marker
   self-contained, `WORKSPACE_SUBDIR == ""` e, em `pathlib`, `Path / "" / x == Path / x`
   ⇒ os caminhos absolutos resolvidos ficam **IDÊNTICOS** aos de antes da migração
   (zero duplicação de segmento).

A edição dos resolvers + a movimentação do marker são **ATÔMICAS no mesmo passo
lógico** (migração 2-camadas — [[ADR-036]] / WF-21): camada 1 com `WORKSPACE_SUBDIR='A+ AGENTS'`
(marker ainda no pai, suíte verde) → camada 2 atômica (cria marker filho + flip
`WORKSPACE_SUBDIR=''` + remove marker-pai/inerte no mesmo passo). Como os alvos
absolutos não mudam, é **MINOR v5.3.0** (não-breaking de comportamento — Q1
ratificada). O `slug_validator` (`ADR-008`) permanece **ANTES** de compor qualquer
`Path` em TODOS os resolvers (RS-RT-001 não regride). Os `sys.path.insert` absolutos
hardcoded nos 13 prompts foram trocados por one-liner ancorado no marker (net-zero).

---

## Alternativas

### Manter o marker no pai e hardcodar `"A+ AGENTS"`
- **Rejeitada:** viola R-07 (path acoplado à pasta-pai) e impede a distribuição
  auto-contida; é o status quo defeituoso.

### Editar os resolvers e mover o marker em passos SEPARADOS
- **Rejeitada:** cria janela de root ambíguo (o segmento `"A+ AGENTS"` duplicaria:
  `A+ AGENTS/A+ AGENTS/…`); AT-01/RS-RT-002 exigem atomicidade ([[ADR-036]]).

### Tratar como v6.0.0 MAJOR
- **Rejeitada:** Q1 ratificou v5.3.0 — caminhos absolutos resolvidos IDÊNTICOS ⇒ não
  há quebra de contrato de comportamento; v6.0.0 fica reservada a quebra REAL.

---

## Invariantes

- **INV-043-01** — Existe **UM** `.workspace-marker.json` canônico, na RAIZ de
  `A+ AGENTS`; nenhum marker ambíguo (pai/inerte) sobrevive na árvore.
- **INV-043-02** — Nenhum resolver de `_paths.py` compõe o literal `"A+ AGENTS"`;
  o segmento é parametrizado por `WORKSPACE_SUBDIR` (vazio no layout self-contained).
- **INV-043-03** — `find_workspace_root()` / `_aplus_root()` resolvem
  deterministicamente para `A+ AGENTS`; `memory_dir()`/`safelog_dir()`/`phase_dir()`
  retornam os MESMOS alvos absolutos de antes da migração (R-01).
- **INV-043-04** — `slug_validator` (`ADR-008`) roda ANTES de compor qualquer
  `Path` em TODOS os resolvers (RS-RT-001 não regride).

---

## Consequências positivas

- `A+ AGENTS` vira pacote distribuível e auto-contido (independente da pasta-pai).
- Resolução determinística do root (marker único canônico; AT-01 mitigado).
- Zero literal `"A+ AGENTS"` nos resolvers de runtime (R-07 reforçado).

---

## Consequências negativas

- A migração estrutural exige atomicidade; risco de janela de quebra se mal
  sequenciada (mitigado por [[ADR-036]] + suíte verde por passo).
- `test_paths.py` precisou ser reescrito (asserts do segmento `"A+ AGENTS"` mudaram);
  `test_adr_canonization.py` teve seu `_aplus_root()` privado repointado para a SSOT.

---

## Custo PD

- **Estimado:** ~1 sessão (maior risco do passe — alteração estrutural na SSOT de
  caminhos; varredura empírica + migração 2-camadas + reescrita de testes).
- **Real (v5.3.0):** MB-01/F4 — 12 composições parametrizadas + 2 fallbacks +
  discovery de `.env` + 13 prompts (net-zero) + reescrita de `test_paths.py` (+3
  testes F4). Suíte 997/28 → 1000/28 verde por passo; canonização Nygard em MB-10 =
  custo marginal.

---

## Rollback

1. Reverter `WORKSPACE_SUBDIR` para `'A+ AGENTS'` e recriar o marker no pai
   (reabre a dependência da pasta-pai — desencorajado; `test_paths.py` falharia).
2. Decisão registrada em `CHANGELOG.md`; conteúdo do marker-pai foi guardado para
   recriação de emergência.

---

## Critério de revisão

Revisar se `find_workspace_root()` passar a falhar em algum harness alternativo, se
um novo marker ambíguo reaparecer na árvore, ou se a distribuição exigir múltiplos
roots (mono-repo). Reavaliar em Audit fresco do #10-Sentinel (Dim 2.7) e no #11-Review.

---

*ADR canonizado por: `04-Executor-Agent` em Bloco MB-10 — Pipeline A+ v5.3.0 (Higiene, Distribuição & Workspace Self-Contained). Decisão tomada e implementada na v5.3.0 (MB-01/F4); fonte de precedência = `implementation-log-higiene-distribuicao-self-contained.md` (SSOT). Fecha a família do antipadrão F9 generalizado (ADR citado-como-implementado vira ARTEFATO obrigatório fiscalizado pela fitness-function G-a).*
