# ADR-061 — Cláusula §13.10: READ-ONLY ESTRITO sobre `ADRs/` (spec física de RS-PA-010)

**Status:** Aceito | **Data:** 2026-07-01 | **Pipeline:** A+ v5.5.0 (REL-02.4 do roadmap-self-improving)
**Refina:** [[ADR-031]] (agente #09-Docs) · **Fiscalizado por:** `_docs_generator._guard_against_adrs_write` + `tests/agents/test_docs_agent_readonly.py`
**Origem histórica:** cláusula §13.10 do escopo `pipeline-a-plus-v43-v45` (arquivo removido no saneamento v5.3.0 — este ADR é a fonte sobrevivente)

> Materializado no ciclo `governanca-v550`. Fecha (parte §13.10 do) achado **PR-05**
> (cláusulas §13.XX sem ADR de origem): "de onde veio a §13.10?" passa a ter
> resposta física. Zero mudança de comportamento — a regra já estava implementada.

---

## Contexto

A cláusula §13.10 nasceu no escopo da suíte v4.3–v4.5 e determinou que o
`#09-Docs-Agent` fosse **READ-ONLY ESTRITO** sobre a pasta `ADRs/`: docs citam
decisões via wikilink em inline-code (`[[ADR-XXX]]`) e NUNCA escrevem/editam
arquivos de ADR. O requisito ganhou o id **RS-PA-010** e enforcement real
(`_guard_against_adrs_write` levanta `PermissionError` para qualquer escrita cujo
path resolva dentro de `ADRs/`; teste dedicado cobre bypass por path relativo).
Porém o documento-fonte (o escopo) foi deletado na higiene v5.3.0 — a cláusula
ficou órfã: citada em 4+ agentes e no README sem origem recuperável (achado PR-05).

## Decisão

**1. Este ADR é a fonte canônica da cláusula §13.10 / RS-PA-010:**

> `ADRs/` é escrita EXCLUSIVA de decisão humana ratificada. O `#09-Docs` (e todo
> agente de documentação) opera READ-ONLY ESTRITO sobre `ADRs/`: qualquer tentativa
> de escrita levanta `PermissionError` e aborta a fase. Docs citam ADRs por
> wikilink-em-inline-code; nunca reproduzem nem editam o conteúdo.

**2. Exceção única — R-CANON:** a canonização de ADRs por agente (escrita física de
decisões JÁ ratificadas pelo operador) é permitida apenas sob autorização explícita
R-03 do ciclo (precedente: `#04-Executor` na v5.2.1, cohort ADR-034..042). Fora
desse regime, escrita em `ADRs/` é violação.

**3. Imutabilidade a jusante:** ADR canonizado não se edita — revisão gera
ADR-revisão novo (regime RS-PA-010 já praticado; este ADR o formaliza).

**4. Rewrite futuro (REL-04):** os agentes passam a CITAR este ADR
em vez de reproduzir a cláusula verbatim — aqui nasce a fonte; a remoção das
cópias é trabalho do REL-04.1.

## Alternativas

### Recuperar o escopo v4.3–v4.5 do baseline git como fonte
- **Rejeitada:** o arquivo está fora da árvore viva por decisão de higiene
  ([[ADR-044]]); fonte canônica precisa estar VIVA e lintável (G-a), não em
  arqueologia de baseline.

### Deixar RS-PA-010 como entrada de catálogo sem ADR
- **Rejeitada:** a cláusula tem enforcement de código e exceção nomeada (R-CANON);
  merece registro Nygard com contexto e consequências — o catálogo aponta para cá.

## Invariantes

- **INV-061-01** — Escrita em `ADRs/` por agente fora do regime R-CANON =
  `PermissionError` + abort (guarda `_docs_generator` preservada).
- **INV-061-02** — ADR físico nunca é editado; revisão = ADR novo.
- **INV-061-03** — RS-PA-010 no `RS_CATALOG` aponta para este ADR como spec.

## Consequências positivas

- Fim da cláusula órfã: §13.10 tem arquivo físico, origem e história.
- O rewrite REL-04 pode remover 4+ reproduções verbatim citando 1 fonte.

## Consequências negativas

- Nenhuma mudança de comportamento — custo é só o documento (aceito: é o ponto).

## Critério de revisão

Revisar no REL-04.7j (rewrite do #09): confirmar que as cópias verbatim foram
substituídas por citação a este ADR. Ajuste via ADR novo (RS-PA-010).

---

*ADR canonizado no ciclo `governanca-v550` (v5.5.0, REL-02.4) — executado em modo
Fable 5 direto conforme recomendação do 00-INDEX do roadmap-self-improving.*
