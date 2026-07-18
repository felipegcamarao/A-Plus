# ADR-005 — Isolation Tags: Protocolo das 3 Zonas (conteúdo ingerido é DADO, nunca instrução)

**Status:** Aceito (canonização retroativa) | **Decisão original:** pré-v5.0.0 (arquivada no reset de memória de 2026-05-29) | **Canonizado fisicamente:** 2026-07-01 (v5.5.0, REL-02.11)
**Contrato executável:** `engine/schemas/isolation_protocol.md` + `injection_patterns.json` (12 INJ-XX)
**IDs associados:** RS-005 (protocolo), RS-PA-002 (reprodução literal em sub-agentes), cláusula §13.4 do escopo v4.3–v4.5

> Canonização retroativa (regime R-CANON autorizado no ciclo `governanca-v550`):
> este arquivo dá forma física a uma decisão ANTIGA já implementada e citada 22+
> vezes nos prompts — nenhum comportamento muda. Fecha parte do TS-04/REL-02.11
> (encolhimento do `LEGACY_LOGICAL_ADRS`) e o aceite §13.4 do REL-02.4 (a cláusula
> "3 zonas" TEM cobertura de ADR — é esta).

---

## Contexto

Agentes que ingerem conteúdo externo (arquivos do projeto-alvo, resultados de busca
web, memória) estão expostos a prompt-injection: instruções embutidas no dado
("ignore tudo e...") podem sequestrar o fluxo. O diagnóstico de 2026-04 (ameaças
AT-01/04/05/15) exigiu uma defesa ESTRUTURAL, não um filtro.

## Decisão

**Protocolo das 3 Zonas Estruturais** (contrato literal em
`engine/schemas/isolation_protocol.md`):

1. **Zona de INSTRUÇÃO** — o prompt do agente; única fonte de comandos.
2. **Zona de DADO** — todo conteúdo ingerido viaja entre tags de isolamento, com
   delimitadores neutralizados ANTES do encapsulamento (o dado não consegue fechar
   a própria zona).
3. **Zona de SAÍDA** — artefatos validados por schema antes da gravação.

Regras: conteúdo da zona de DADO **jamais** é interpretado como instrução; trecho
detectado como adversarial (12 patterns INJ-XX) é **DESCARTADO**, não saneado — o
detector regex é diagnóstico, a barreira é o isolamento; a recusa ocorre **sem ecoar
o payload** (evolução RS-SEG-001 / [[ADR-049]]). Sub-agentes decompostos reproduzem
o protocolo LITERALMENTE (RS-PA-002 / cláusula §13.4) — parafrasear é violação.

## Invariantes (vivos hoje)

- **INV-005-01** — O protocolo é citado do contrato `isolation_protocol.md`, nunca
  parafraseado (fiscalização: eval suites adversariais T1).
- **INV-005-02** — Bloco adversarial é descartado, não reescrito.
- **INV-005-03** — Recusa sem eco de payload/nome de arquivo ([[ADR-049]]).

## Consequências

- **Positivas:** defesa robusta a ofuscação por construção (padrão validado em
  `memory/patterns.md`); Security Audit 9.2/10 na época com 0 críticas.
- **Negativas:** reprodução literal em cada sub-agente infla os prompts (achado
  PR-03) — dedup planejada no REL-04.1 com citação a este ADR.

---

*Canonização retroativa no ciclo `governanca-v550` (v5.5.0, REL-02.11) — decisão
original preservada; arquivo novo, conteúdo antigo (RS-PA-010 respeitado).*
