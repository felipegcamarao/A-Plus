# ADR-076 — Safelog multi-processo em Windows/NTFS: fila por PID + merge determinístico (S2), decidido por benchmark medido

**Status:** Aceito | **Data:** 2026-07-04 | **Pipeline:** A+ v6.2.0 (REL-06.4 do roadmap-self-improving, ciclo `engine-v620`, bloco MB-3)
**Relaciona:** [[ADR-006]] (SafeLog jsonl anti-leak — o contrato append-only/schema que este ADR NÃO pode quebrar, K-02), [[ADR-041]] (safelog cross-projeto na engine — o arquivo único que os processos disputam), [[ADR-074]] (enterro do SQLite — banco embutido PROIBIDO como saída, critério objetivo não atingido), [[ADR-075]] (precedente do ciclo: decisão canonizada NO commit da implementação com sentinela migrada)

> Fecha **EN-06**: o caminho de escrita do `helpers/safelog.py` cobria só
> multi-THREAD (`threading.Lock` + `O_APPEND`); entre PROCESSOS (2 subagents
> paralelos da fase 5 — cenário vivo do v6), o `O_APPEND` emulado pela CRT do
> Windows **perde e corrompe linhas**. A saída foi decidida por benchmark com
> critério pré-fixado, nunca por preferência (mandato REL-06.4).

---

## Contexto

- O safelog é a fonte do uso medido do próprio ciclo (MB-4/MB-6 consomem
  `engine/safelog.jsonl`, telemetria real v5.3.0→v6.1.0). Corromper o caminho
  de escrita é a ameaça dominante do bloco (AT-02).
- No Windows, `os.O_APPEND` é **emulado pela CRT** (lseek(END)+WriteFile, não
  `FILE_APPEND_DATA` atômico): entre processos há janela de corrida real. O
  comentário histórico do módulo ("para multi-processo basta o O_APPEND do
  kernel") era falso nesta plataforma.
- Mandato do REL-06.4: decidir entre **S1** (lock de arquivo
  `msvcrt.locking`) e **S2** (fila por processo + merge determinístico) por
  **benchmark medido com critério pré-fixado**; banco embutido proibido
  ([[ADR-074]] — critério objetivo de reabertura não atingido).

## Benchmark (MB-3 passo 3.1 — NTFS real, critério fixado ANTES da execução)

Harness: N processos com largada simultânea (Barrier), M linhas JSON realistas
(~380 bytes) cada, uid único por linha; integridade verificada no arquivo final
(perda/corrupção/duplicata exatas); latência `perf_counter` por chamada.
S0 = status quo (referência, não-candidato). Run principal 8×250 (2000 linhas):

| Cenário | Perdidas | Corrompidas | Duplicadas | p50 | p95 | p99 | máx | Observação |
|---|---|---|---|---|---|---|---|---|
| S0 `O_APPEND` puro | **563** | **12** | 0 | 0,604 ms | 0,790 ms | 0,900 ms | 1,7 ms | REPROVADO (eliminatório) |
| S1 lock `msvcrt` (spin 0,2 ms) | 0 | 0 | 0 | 0,191 ms | **10,104 ms** | 22,062 ms | 49,7 ms | 5631 retries de lock |
| S2 fila por PID + merge | 0 | 0 | 0 | 0,760 ms | **0,948 ms** | 1,163 ms | 2,4 ms | merge total 6,2 ms/2000 linhas |

Reprodutibilidade: 2ª rodada 8×250 → S1 p95 9,613 ms vs S2 0,993 ms; rodada
4×100 → S1 3,591 ms vs S2 0,453 ms (S0 perdeu linhas em TODAS: 602 e 104).

**Critério pré-fixado:** (1) eliminatório: zero perda/corrupção/duplicata;
(2) menor p95 de escrita; (3) empate técnico (|Δp95| ≤ max(1 ms, 25% do menor))
→ menos partes móveis (S1). **Resultado:** S0 eliminado; S1 e S2 íntegros;
Δp95 = 9,156 ms ≫ margem de 1 ms → **S2 vence pelos números** (~10× menor p95
sob contenção: o spin-lock serializa e paga a granularidade de sleep do
Windows; a fila escreve sem contenção).

## Decisão

1. **Fila por PID + merge determinístico (S2)** em `helpers/safelog.py`, com
   forma de produção que preserva o contrato síncrono dos consumidores:
   - **caminho não-contendido:** lock de arquivo NÃO-bloqueante (sidecar
     `safelog.jsonl.lock`, `msvcrt.locking`/`flock`) adquirido ⇒ merge das
     filas pendentes + append direto no `safelog.jsonl` (a entrada fica
     visível ao retornar — os testes/consumidores existentes passam SEM
     edição, K-02);
   - **sob contenção:** lock ocupado ⇒ append `O_APPEND` na fila do próprio
     processo (`safelog.jsonl.<pid>.part`), **sem espera** — exatamente o
     caminho medido no benchmark; o merge fica para o próximo detentor do
     lock ou para `read_safelog` (merge-on-read com espera limitada).
2. **Merge determinístico com rename como ponto de commit:** partes ordenadas
   por nome; `os.rename` falha se um escritor segura o handle (a parte fica
   intacta para o próximo merge — zero perda); conteúdo apendado no principal
   SOB o lock; intermediário removido (zero duplicata). Um `.merging` órfão
   (crash entre append e remove) NUNCA é re-mesclado automaticamente —
   zero-duplicata por construção; o conteúdo permanece em disco para
   recuperação manual (telemetria é best-effort, R-01).
3. **RS-SLG-004 (anti-leak da fila):** as linhas dos intermediários por-PID
   são as MESMAS já validadas pelo `SafeLogEntry` (schema `extra=forbid` —
   mesma cadeia de sanitização do arquivo principal); nenhum payload
   não-sanitizado em repouso fora da cadeia; intermediários são consumidos e
   removidos no merge. Lockfile/filas entram no `.gitignore` (mesma política
   do `safelog.jsonl` runtime — R-06).
4. **Rotação ([lazy] ADR-017) endurecida:** truncar o principal agora exige o
   mesmo lock de arquivo; lock ocupado ⇒ rotação adiada para o próximo tick.
5. **Aceite executável:** stress permanente com N processos REAIS
   (`tests/test_safelog_multiprocess_stress.py`) — contagem exata, todas as
   linhas parseáveis contra `SafeLogEntry`, zero duplicata, nenhum
   intermediário sobrevivente ao merge (condição de release 3 do passaporte).

## Alternativas rejeitadas

### S1 — lock de arquivo `msvcrt.locking` em todo append

- Íntegro no eliminatório, mas p95 ~10× pior sob contenção (10,104 ms vs
  0,948 ms; 5631 retries) — fora da margem de empate pré-fixada. `LK_LOCK`
  bloqueante seria ainda pior (granularidade de retry de 1 s da CRT).

### Banco embutido (SQLite/WAL)

- PROIBIDO por [[ADR-074]]: o critério objetivo de reabertura (dor medida de
  concorrência não-resolvível com arquivo + lock) NÃO foi atingido — este
  ADR prova exatamente o contrário (resolvível com arquivo + lock + fila).
  Manteria-se ainda o custo enterrado lá: dependência, formato binário
  opaco ao `jq`/git e quebra do contrato append-only auditável.

### `CreateFile(FILE_APPEND_DATA)` via ctypes

- Append atômico de kernel real, mas fora do mandato do benchmark (S1 vs S2),
  dependente de chamada Win32 crua (ctypes) sem paridade POSIX e de auditoria
  adicional — partes móveis novas sem número medido que as justifique.

## Invariantes

- **INV-076-01** — Append-only preservado: nenhuma linha já gravada em
  `safelog.jsonl` é reescrita/reordenada/removida pelo mecanismo; o merge
  APENAS apende ([[ADR-006]]/[[ADR-041]]; o histórico real v5.3.0→v6.1.0 é
  insumo do MB-4 e permanece bit-idêntico).
- **INV-076-02** — Zero perda/duplicata por construção: rename é o único
  ponto de commit da fila; conteúdo entra no principal exatamente uma vez;
  `.merging` órfão nunca é re-mesclado automaticamente.
- **INV-076-03** — Intermediários dentro da cadeia anti-leak: filas por-PID
  contêm somente linhas `SafeLogEntry` já validadas (mesma sanitização do
  principal) e são consumidas/removidas no merge (RS-SLG-004); lockfile não
  contém dados.
- **INV-076-04** — Escrita nunca bloqueia o pipeline: caminho contendido não
  espera (fila própria); merge-on-read tem espera limitada; toda falha
  degrada com `RuntimeWarning` (R-01).

## Consequências

**Positivas:** escrita concorrente entre processos íntegra no Windows/NTFS
(2 subagents paralelos da fase 5 podem logar sem corromper a fonte do uso
medido); p95 de escrita sob contenção ~10× menor que a alternativa de lock
puro; caminho único de leitura (`read_safelog`) devolve visão completa;
rotação não pode mais truncar sob append concorrente.

**Negativas:** dois arquivos runtime novos ao lado do safelog (lockfile
persistente + filas transitórias) — gitignorados, mesma política R-06; linhas
de PIDs distintos podem intercalar fora de ordem cronológica estrita no
principal (timestamps por entrada preservam a ordenação lógica; consumidores
agregam, não dependem de ordem física); janela teórica de crash entre append
e remove deixa `.merging` órfão em disco (dado preservado, não duplicado).

## Rollback

Reverter o commit do bloco MB-3 (mecanismo + testes são um diff atômico): o
caminho de escrita volta a `threading.Lock` + `O_APPEND` — reabre EN-06
(perda medida sob multi-processo), mas nenhum dado já gravado é afetado
(append-only bit-idêntico antes/depois).

## Critério de revisão

Se o CPython expor append atômico de kernel no Windows (ou o workload passar
a exigir leitura concorrente de baixa latência com ordenação física estrita),
reabrir em ADR novo com benchmark equivalente (mesmo critério eliminatório →
p95 → partes móveis). A proibição de banco embutido segue regida pelo
critério objetivo do [[ADR-074]].

---

*ADR canonizado no ciclo `engine-v620` (v6.2.0, REL-06.4 — MB-3), com a
sentinela do gate G-a migrada no mesmo commit (histórico 050→060→070→074→
075→076→próximo id livre).*
