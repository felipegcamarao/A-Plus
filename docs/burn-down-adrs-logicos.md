# Burn-down dos 9 ADRs lógicos — disposição (REL-04)

> **Contexto:** 9 ADRs são citados nos prompts v5 (`agents/**`) sem arquivo físico em
> `ADRs/` — herança do reset de memória de 2026-05-29. O gate `test_adr_canonization`
> os mantém num freeze com proveniência por item (`LEGACY_LOGICAL_ADR_PROVENANCE`,
> ADR-067). O DEBT §3 destina o burn-down ao REL-04.
>
> **Estratégia (REL-04, commit C10 + C15):** a decisão de disposição (viva vs morta) é
> registrada AQUI no C10. A execução do freeze-shrink acontece no **C15**, quando
> `agents/` é arquivada em `History/agents-v5.3.0/` — o gate exclui `History/` top-level
> da varredura, então as citações saem do escopo do gate e o freeze pode esvaziar sem
> editar os textos v5 (que são congelados, nunca reescritos — ADR-039/ADR-072). Nenhuma
> disposição fabrica conteúdo de ADR que não pode ser sourceado fielmente.

## Disposição por item (medição de citações: 2026-07-01)

| ADR | Citações | Tema | Disposição | Racional |
|---|---|---|---|---|
| ADR-004 | 9 | Validação executável de artefatos por schema Pydantic (`extra="forbid"`, frontmatter YAML machine-validável) | **VIVA** — princípio em vigor | Embodied nos schemas físicos (`_base.StrictModel`, todos os `*_schema.py`) e no gate do `/pipeline` (`validate_artifact`). Canonizar como arquivo Nygard num ciclo futuro OU deixar o freeze esvaziar no C15 (o princípio segue vivo no código, não depende do texto v5). |
| ADR-008 | 6 | Protocolo das 3 Zonas + regex compartilhados | **MORTA (superseded)** | Superseposta por [[ADR-005]] (3 zonas, físico) + [[ADR-070]] (regex/INJ como SSOT no hook). A skill `protocolos-aplus` é a nova casa das 3 zonas. Óbito registrado no CHANGELOG v6.0.0. |
| ADR-012 | 8 | SSOT do handoff (`auto_handoff.emit()`) | **VIVA** — princípio em vigor | Embodied em `helpers/auto_handoff.py` + `references/validacao-handoff.md`. O orquestrador `/pipeline` (ADR-073) é o consumidor canônico. Freeze esvazia no C15. |
| ADR-020 | 8 | Frontmatter YAML canônico + `SubPlanoSchema` | **VIVA** — princípio em vigor | Embodied em `sub_plano_schema.py` e no subagent `plan`. Freeze esvazia no C15. |
| ADR-022 | 3 | (tema não recuperável do texto v5) | **DEFER → esvazia no C15** | Baixo sinal; citações saem do escopo do gate ao arquivar `agents/`. Sem fabricar conteúdo. |
| ADR-023 | 3 | (tema não recuperável) | **DEFER → esvazia no C15** | idem. |
| ADR-010 | 2 | Eval suite formal | **VIVA (superseded na prática)** | Superseposta por [[ADR-068]] (eval semântica) + harness T1-T5. Freeze esvazia no C15. |
| ADR-002 | 2 | (tema não recuperável) | **DEFER → esvazia no C15** | idem ADR-022. |
| ADR-001 | 1 | (tema não recuperável) | **DEFER → esvazia no C15** | Menor sinal (1 citação); esvazia no C15. |

## Execução

- **C10 (este commit):** disposição decidida e registrada; skills opcionais migradas.
- **C15:** ao `git mv agents/ History/agents-v5.3.0/`, as 9 citações saem do escopo do
  gate `collect_source_files` (que exclui `History/` top-level). `LEGACY_LOGICAL_ADRS`
  é então reduzido a `∅` (ou ao subconjunto ainda citado por `implementation-log*` de
  projetos v5, se houver) e o gate segue verde. Os óbitos de ADR-008/010 (superseded)
  entram no CHANGELOG v6.0.0.
- Princípios VIVOS (004/012/020) permanecem embodied no código e nos artefatos v6; sua
  canonização formal como arquivo Nygard é opcional e pode ocorrer num ciclo futuro sem
  bloquear o REL-04.
