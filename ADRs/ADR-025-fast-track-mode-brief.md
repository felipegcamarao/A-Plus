# ADR-025 — Modo Fast-Track no #00-Brief-Agent

**Status:** Aceito | **Data:** 2026-05-22 | **Pipeline:** A+ v4.2.1
**Estende:** Fluxo canônico Brief→Brainstorm (ADR canônico do #01)
**Acompanha:** ADR-024 (Handoff Confirmation Gate)
**Canonizado em:** v4.2.1 (Handoff Confirmation + Fast-Track release)

---

## Contexto

Em projetos onde o `context-[slug].md` já captura o essencial (modo Retro com
inferência rica de codebase pré-existente, ou usuários experientes em modo
Greenfield que já trazem brief detalhado), o **ciclo completo das 5 fases Q&A**
do `#01-Brainstorm-Agent` (01a-captura → 01b-deep-dive → 01c-pesquisa →
01d-refinamento → 01e-entregavel) pode ser percebido como overhead.

Cada fase do Brainstorm é desenhada para **maximizar profundidade** com
perguntas exaustivas (R-INV #1 do agente Brainstorm). Mas quando o usuário
**já sabe** o que quer e tem context.md maduro, o valor marginal das 5 fases
cai significativamente — o tempo investido seria melhor gasto avançando para
#02-Threat ou #03-Plan diretamente.

A Pipeline A+ deve oferecer um modo **"passe rápido"** controlado pelo próprio
usuário ao final da Fase 0 (Brief). A decisão tem que ser:
- **Explícita** — perguntada pelo agente, não inferida pelo LLM.
- **Persistida** — gravada no passaporte `context-[slug].md` para que agentes
  downstream sabem o que aconteceu.
- **Auditável** — Sentinel deve conseguir identificar projetos Fast-Track
  retrospectivamente.

---

## Decisão

**Adicionar Fase 4 ao `#00-Brief-Agent` — escolha explícita do modo de
execução da Pipeline.**

Ao final da Fase 0 (após gerar e salvar o `context-[slug].md`), o agente
exibe ao usuário uma pergunta canônica literal:

```
🎚️ MODO DE EXECUÇÃO DA PIPELINE — escolha:

  [1] MODO COMPLETO (default, recomendado para projetos novos):
      #01-Brainstorm-Agent executa todas as 5 fases de Q&A
      (01a → 01b → 01c → 01d → 01e). Ao final, você confirma transição
      para o restante da pipeline.

  [2] MODO FAST-TRACK (pula Q&A do Brainstorm):
      Brainstorm-Agent é PULADO. context-[slug].md é tratado como input
      suficiente. Handoff automático segue direto para #02-Threat
      (ou #03-Plan, conforme pertinência) e encadeia até o final.

Responda "1"/"completo" ou "2"/"fast-track".
```

**Persistência:** o modo escolhido é gravado em `context-[slug].md` no campo
novo `modo_execucao_pipeline: Literal["completo", "fast_track"]` (aditivo,
default `"completo"` para backwards-compat).

**Comportamento por modo:**

| Modo | Próximo agente | Brainstorm Q&A | escopo-[slug].md | `require_user_confirmation` |
|---|---|---|---|---|
| **completo** (default) | `#01-Brainstorm` | SIM (5 fases) | gerado por 01e | `True` (ADR-024) |
| **fast_track** | `#02-Threat` ou `#03-Plan` | NÃO (pulado) | sintético via `_synth_escopo.py` | `False` (encadeamento auto) |

**Critério de roteamento Fast-Track → #03-Plan (vs default #02-Threat):**
- `tipo_projeto ∈ {"CLI", "FerramentaInterna"}` **E**
- `requisitos_seguranca` vazio ou apenas itens com `severity != "critico"`

Caso contrário, Fast-Track aponta para `"02-threat"`.

**Helper canônico:** `helpers/_synth_escopo.py` gera `escopo-[slug].md` mínimo
viável a partir do `context.md` (visão geral, MVP top-5 inferido de
`metricas_sucesso`, stack do passaporte). Frontmatter inclui flag
`is_synthetic: true` para que agentes downstream (#03 especialmente) saibam
que o escopo não veio de deep-dive humano.

---

## Alternativas Avaliadas

| Alternativa | Vantagem | Motivo de rejeição |
|---|---|---|
| Flag em `context.md` lida silenciosamente por #01 | Sem nova fase | Não-explícita; usuário não consciente da escolha |
| Comando CLI `--skip-brainstorm` em runtime | Idiomático CLI | Pipeline é prompt-driven, não CLI puro |
| Brainstorm "silent mode" (sem perguntas) | Mantém #01 no fluxo | Complexidade do #01 dobra; pular é mais simples |
| Sempre pular Brainstorm e exigir context.md detalhado | Fluxo único | Quebra usuários que precisam do deep-dive |
| Default Fast-Track quando context.md tem > N campos populados | Inferência rica | LLM-dependent; usuário pode discordar; não-determinístico |

---

## Consequências

**Positivas:**
- ✅ Usuários experientes ganham fluxo enxuto (1 confirmação só ao final do Brief).
- ✅ Usuários novos mantêm fluxo completo com perguntas exaustivas (default).
- ✅ Decisão é **EXPLÍCITA** do usuário (não inferida pelo LLM).
- ✅ Modo é persistido no passaporte e auditável (Sentinel pode rastrear).
- ✅ Compatível com ADR-024: Fast-Track usa `require_user_confirmation=False`
  para permitir encadeamento automático até #08.

**Negativas:**
- ⚠️ Em Fast-Track, `escopo-[slug].md` gerado sinteticamente tem **menor
  profundidade** que um escopo deep-dive — documentado no `00-INDEX.md`
  da suíte gerada pelo #03-Plan, e marcado com `is_synthetic: true`.
- ⚠️ #03-Plan pode precisar pedir revisão de escopo se sintético for raso
  demais — design feature.

**Neutras:**
- ⚪ `_synth_escopo.py` é determinístico (Python puro, sem LLM) — preserva
  garantias de auditabilidade.
- ⚪ Gate executável em `#00-Brief` bloqueia se `modo_execucao_pipeline`
  não populado — usuário não pode "esquecer" de escolher.

---

## Critério de revisão

Revisar em **60 dias** após release v4.2.1. Métricas:
1. **% de projetos novos que escolhem Fast-Track** — esperado 10-30%
   (varia com perfil do usuário).
2. **% de projetos Fast-Track que precisaram refazer o escopo via #01
   manual depois** — se > 20%, sinal de que o synth é raso demais.
3. **Feedback qualitativo** sobre profundidade do escopo sintético em #03.
4. **Latência média Brief → Plan** em ambos os modos — Fast-Track deve
   ser ≥ 60% mais rápido para ganho operacional real.

**Critério de reversão:**
- Se Fast-Track for usado em < 5% dos projetos em 60 dias → considerar
  remoção (não justifica complexidade do helper).
- Se Fast-Track for usado em > 70% dos projetos → revisitar se o Brainstorm
  precisa ser repensado (talvez o problema está em #01 ser pesado demais).

---

## Anexo — Diagramas dos dois modos

### Modo COMPLETO (default)
```
#00-Brief → [gate copilable] → #01-Brainstorm → 01a..01e
                                                    ↓
                                            [gate copilable ou auto]
                                                    ↓
                                            #02-Threat → ... → #08
```

### Modo FAST-TRACK
```
#00-Brief → _synth_escopo → emit(skip_brainstorm=True, mode=auto)
                                                    ↓
                                            #02-Threat → ... → #08
                                  (sem gates humanos entre #02 e #08)
```

---

*ADR canonizado por: 03-Plan-Agent (sessão interativa) + 04-Executor-Agent | 2026-05-22 → 2026-05-25*
