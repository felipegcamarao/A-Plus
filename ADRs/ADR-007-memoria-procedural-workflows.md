# ADR-007 — 4ª categoria de memória: procedural (`workflows.md`, WF-NN)

**Status:** Aceito (canonização retroativa) | **Decisão original:** pré-v5.0.0 (arquivada no reset de memória de 2026-05-29) | **Canonizado fisicamente:** 2026-07-01 (v5.5.0, REL-02.11)
**Contrato executável:** `engine/helpers/memory_writer.py` / `memory_reader.py` (RS-012/013/014/015)

> Canonização retroativa (R-CANON, ciclo `governanca-v550`): decisão antiga já
> implementada, citada 15+ vezes nos prompts. Nenhum comportamento muda.

---

## Contexto

A memória cross-projeto tinha 3 categorias semânticas (`patterns.md`,
`antipatterns.md`, `tech-decisions.md`) + 1 episódica (`projetos.md`). Faltava
lugar para conhecimento PROCEDURAL — sequências de tool-use confirmadas em
projetos reais ("como fazer X nesta stack"), que não são padrão nem decisão.

## Decisão

**Criar a categoria procedural `memory/workflows.md`**, com entradas identificadas
como **WF-NN** (nomenclatura perpétua — [[ADR-057]]). Regras:

- Escrita SÓ pelo `#12-Retrospective` via `memory_writer.write_entry` (quarantine
  write-time RS-013; hash de integridade RS-012; audit trail RS-015).
- Leitura por TODOS os agentes via `memory_reader` (RS-014).
- Um WF só é promovido/confirmado com evidência de projeto real; WF sem
  confirmação é dívida de decay (achado GV-18 — destino REL-05.3).

## Invariantes (vivos hoje)

- **INV-007-01** — 4 categorias canônicas + episódica + backlog; categoria nova
  exige ADR.
- **INV-007-02** — WF-NN referenciável por wikilink (`[[WF-NN]]` — [[ADR-033]]).
- **INV-007-03** — Todo protocolo de memória dos agentes passa por
  `memory_reader`/`memory_writer` — nunca leitura/escrita direta dos .md.

## Consequências

- **Positivas:** aprendizado procedural sobrevive entre projetos (WF-19/WF-20/WF-21
  confirmados ≥3 versões); base do loop fechado planejado no REL-05.
- **Negativas:** memória hoje é write-only na prática (GV-16) — o consumo
  sistemático é exatamente o gap que o REL-05 fecha.

---

*Canonização retroativa no ciclo `governanca-v550` (v5.5.0, REL-02.11) — decisão
original preservada; arquivo novo, conteúdo antigo (RS-PA-010 respeitado).*
