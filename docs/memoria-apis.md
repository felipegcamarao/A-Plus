# Memória da Pipeline — quando usar a API Python vs. a CLI do `memory_writer`

> **Doc canônico (v5.5.0 / REL-02.6 — fecha o achado PR-08:** duas APIs de memória
> para o mesmo propósito sem doc de qual usar quando**).** As duas interfaces são a
> MESMA implementação (`engine/helpers/memory_writer.py`): a CLI é um wrapper fino
> de `write_entry` — não existem dois trilhos de escrita, existem duas PORTAS para
> o mesmo trilho (quarantine RS-013, hash RS-012, audit RS-015 idênticos).
>
> **Convergência de código consumada (ciclo v6.1.0 / REL-05.5):** o que este doc
> descrevia como intenção agora é realidade verificada por teste — a CLI delega
> 100% a `write_entry` (prova: `tests/helpers/test_memory_single_write_path.py`),
> uma varredura automatizada garante que NENHUM código do engine escreve em
> `memory/*.md` fora do `memory_writer` (as únicas exceções sancionadas são a
> quarentena read-time do `memory_reader` e o trilho de audit do `_audit`), e o
> bug de invocação em module-mode foi corrigido: `python -m helpers.memory_reader`
> e `python -m helpers.memory_writer` funcionam com cwd em `engine/` (antes só o
> modo script funcionava — `ModuleNotFoundError` corrigido com import híbrido;
> prova: `tests/helpers/test_memory_cli_modes.py`). O armazenamento permanece
> texto versionado por git, conforme o [[ADR-074]] (enterro definitivo da
> memória SQLite — reabertura somente pelo critério objetivo de telemetria
> registrado no próprio ADR).

## Regra de decisão

| Situação | Use | Por quê |
|---|---|---|
| Agente em Modo Agente com Python disponível (caso canônico: `#12-Retrospective`) | **API Python** `memory_writer.write_entry(...)` | Passa `dict`/`list` nativos, recebe o resultado estruturado (id, quarantine) para registrar no artefato; erro vira exceção tratável na mesma sessão. |
| Operador humano no terminal, hooks de shell, scripts PowerShell/CI | **CLI** `python -m helpers.memory_writer --file ... --tipo ...` | Não exige sessão Python; corpo e input vêm de arquivos (`--body-file`/`--input-raw-file`), exit codes estáveis (0 ok / 1 runtime / 2 validação) para automação. |
| Sub-agente sem contexto de import do `engine/` | **CLI** | O one-liner de bootstrap de `sys.path` não é necessário; subprocess com argv-list (RS-009). |

**Nunca:** escrever nos `.md` de memória diretamente (viola RS-013/014/015 — a
entrada nasce sem quarantine/hash/audit e será quarentenada no read). Desde o
REL-05.5 essa regra é um fitness automatizado da suíte, não só convenção.

A mesma tabela de decisão vale para as operações de curadoria introduzidas no
ciclo v6.1.0 (REL-05.3 — deleção e reabilitação de entradas): elas entram no
`memory_writer` como novas operações do MESMO trilho (1 linha de audit por
operação, RS-015; nunca edição direta dos `.md`).

## Exit codes da CLI (estáveis, para automação)

| Exit | Significado |
|---|---|
| `0` | Operação concluída (resultado JSON no stdout — inclui `entry_id` e `quarantine`) |
| `1` | Erro de runtime (ex.: `injection_patterns.json` ausente) — JSON de erro no stderr |
| `2` | Erro de validação (tipo inválido, cap de tokens, frontmatter incompleto) — JSON de erro no stderr |

Os mesmos exit codes valem para os subcomandos de curadoria (`delete` /
`rehabilitate`); numa reabilitação que RE-quarentena (conteúdo com padrão INJ)
o exit é `0` — a operação foi concluída e o campo `rehabilitated: false` do
JSON carrega o veredito.

## Curadoria (v6.1.0 / REL-05.3) — deleção, reabilitação e o gate executável

Operações do MESMO trilho (1 linha de audit por operação em
`memory/_memory_audit.md` — RS-015; nunca edição direta dos `.md`). Comandos
SEMPRE de `./engine` (PROC-04; venv `A+ AGENTS/.venv`).

**Deletar UMA entrada (justificativa obrigatória):**

```bash
python -m helpers.memory_writer delete \
  --file ../memory/patterns.md --id <uuid-da-entrada> \
  --justificativa "decay terminal: N=3 ciclos sem aplicacao" \
  --audit-file ../memory/_memory_audit.md
```

**Reabilitar UMA entrada (MEM-01 re-hash / MEM-02 saída de quarentena) — o
re-scan de injection roda ANTES de conceder hash (RS-INJ-005, anti-lavagem):**

```bash
python -m helpers.memory_writer rehabilitate \
  --file ../memory/workflows.md --id <uuid-da-entrada> \
  --justificativa "confirmado com evidencia no ciclo v6.1.0" \
  --audit-file ../memory/_memory_audit.md
```

Conteúdo limpo → re-hash + `quarantine: false` + `verificado_em` atualizado
(volta a ser surfaced pelo `memory_reader` sem mudança no filtering — RS-014).
Conteúdo com padrão INJ → RE-quarentenado; o hash **não** é tocado.

**Gate executável** (fase 7 — "retrospectiva não encerra com backlog
não-triado"; `Pendente` não é destino terminal):

```bash
python -m helpers._curation_gate --backlog ../memory/agent-improvement-backlog.md \
  --version v6.1.0    # exit 0 satisfeito / exit 3 bloqueado (lista acionável)
```

O mesmo gate roda DENTRO do `_cycle_gate` da fase 7 quando o orquestrador
passa `--curation-backlog` (e `--curation-version` para o passe de sunset da
regra REL-02.9 / ADR-058) — sem backlog informado o subgate não se aplica
(ciclos legados intactos).

### Procedimento do passe em massa (RS-CUR-002 / RS-REV-007 — gate humano próprio, Q1)

O 1º passe real roda na retrospective do ciclo `memoria-v610` sobre os alvos
nominais: backlog integral (todo item → aplicado-no-ciclo / DEBT.md com
dono+ciclo-alvo / deletado com justificativa), WF-12..22 (confirmar com
evidência via `rehabilitate` ou deletar), MEM-01 (re-hash via `rehabilitate`),
MEM-02 (saída de quarentena só via re-scan), PROC-01..04 e o sunset do
catálogo RS-*/R-*.

1. **Gerar a tabela de triagem** (proposta por código; read-only, exit 0):

   ```bash
   python -m helpers._curation_gate --report \
     --backlog ../memory/agent-improvement-backlog.md \
     --memoria ../memory/patterns.md,../memory/antipatterns.md,../memory/workflows.md,../memory/projetos.md \
     --workflows ../memory/workflows.md --cutoff 2026-06-01 \
     --version v6.1.0 \
     --decay-candidates "<ids do aggregate_run, se houver historico>"
   ```

2. **Executar a triagem STAGED**: cada veredito vira uma chamada de
   `delete`/`rehabilitate` acima (ou edição de `Status` do backlog para
   `Aplicado…`/`DEBT — dono: …; ciclo-alvo: REL-NN`/`Deletado … —
   justificativa: …`) — as mudanças ficam **apenas staged**, nenhum commit.
3. **Apresentar a tabela item → veredito → justificativa ao operador** e
   registrar o **GO textual** (gate humano PRÓPRIO da curadoria — decisão Q1).
   Sem GO: deleções permanecem staged e o ciclo **não encerra** (fail-closed).
4. **Commit DEDICADO** do passe, sem código misturado (RS-REV-007):

   ```bash
   git add memory/ && git commit -m "chore(memoria): passe de curadoria v6.1.0 (GO registrado)"
   ```

   Rollback provado por teste: `git revert <commit>` restaura as entradas
   deletadas legíveis ao reader (hash preservado pela restauração
   byte-idêntica — `tests/helpers/test_memory_curation.py`).
5. **Re-rodar o gate** (`--curation-backlog` no `_cycle_gate` da fase 7):
   exit 0 = mandato satisfeito; só então o encerramento (status `done`) passa.

## Assinaturas (referência rápida)

**Python (SSOT):**

```python
from helpers import memory_writer
res = memory_writer.write_entry(
    file=..., tipo=..., origem={...}, body=...,
    context_tags=[...], input_raw=..., patterns_path=..., audit_file=...,
)
```

**CLI (wrapper 1:1 de `write_entry`):**

```bash
python -m helpers.memory_writer --file <destino> --tipo <tipo> \
  --projeto <slug> --arquivo <origem-relativa> --sessao_id <id> --data <ISO8601> \
  --input-raw-file <path> --body-file <path> --tags a,b,c
```

## Cuidados comuns às duas portas

- Body **sem nenhum backtick**, `$(...)` ou `{{...}}` — o INJ-09 casa qualquer
  inline-code e joga a entrada em quarentena.
- `--audit-file`/`audit_file` deve apontar para o trilho canônico
  (`_memory_audit.md`) — divergência aqui causou a fusão forçada do
  `memory/audit.md` na v5.4.0 (REL-01.4).
- Editar body de entrada existente quebra `hash_content` (RS-012) → quarentena.
  Reconfirmação = no-op; conteúdo novo = append.

---

*Criado no ciclo `governanca-v550` (v5.5.0, REL-02.6) para resolver a ambiguidade
OPERACIONAL. A unificação de CÓDIGO das duas portas foi executada no ciclo
`memoria-v610` (v6.1.0, REL-05.5): caminho único provado por varredura
automatizada, CLI wrapper fino 1:1 provado por teste e module-mode funcional
(PROC-04, cwd `engine/`) — defesas RS-012/013/014/015 idênticas antes/depois.*
