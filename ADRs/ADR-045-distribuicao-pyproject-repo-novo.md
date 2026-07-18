# ADR-045 — Distribuição: pyproject + requirements consolidado + CI + repo novo sem git history

**Status:** Aceito | **Data:** 2026-06-02 | **Pipeline:** A+ v5.3.0 | **Canonizado em:** v5.3.0 (Bloco MB-10 — fonte = `implementation-log` do #04-Executor v5.3.0, MB-09)
**Refina / Replica:** [[ADR-043]] (workspace self-contained — pré-requisito da distribuição auto-contida) · [[ADR-044]] (DELETE-100 — o pacote limpo é a base do smoke) · relaciona-se a `ADR-006` (anti-leak — logical legado, sem arquivo físico) e [[ADR-033]] (gate de wikilinks no CI)

---

## Contexto

A `A+ AGENTS` não era instalável: `requirements` estava **split** em
`engine/helpers/` (`requirements.txt` + `requirements-dev.txt`), sem `pyproject.toml`
e sem CI da suíte. O histórico git de desenvolvimento continha registros que NÃO
devem viajar no pacote (vazamento IRREVERSÍVEL após push — AT-10/RS-SUP-001). Um
`.gitignore` fraco deixaria `.env`/segredos serem versionados.

---

## Decisão

Tornar a `A+ AGENTS` **instalável/distribuível** (esboço dentro do pacote;
AUTORIZAÇÃO-#04-C: só esboçar, não extrair repo novo nem push):

1. **`pyproject.toml`** (PEP 517/518; `name=pipeline-a-plus`, `version=5.3.0`,
   `requires-python>=3.12`, **deps de runtime FIXADAS** — supply-chain; metadados
   GENÉRICOS, 0-PII). Config de build **isolada** do runtime (a suíte roda com
   `-c engine/pytest.ini`; o `pyproject` não é importado por nenhum helper/teste — R-01).
2. **`requirements.txt` + `requirements-dev.txt` CONSOLIDADOS no top-level** (espelham
   o `pyproject`; o split histórico em `engine/helpers/` é preservado como espelho
   — docs/testes ainda o referenciam; sem deleção ⇒ R-DEL não se aplica).
3. **CI esboço** (`.github/workflows/ci.yml`): suíte (R-01) + fitness-functions
   (G-a / zero-poluição / wikilinks `--scope=new` / G-b `--lint-bare-adr` / paths).
   Complementa o `validate-wikilinks.yml` pré-existente (`--all`, RS-PA-011).
4. **`.gitignore`** endurecido: mescla os padrões fortes de segredo
   (`*.key`/`*.pem`/`*.p12`/`credentials.json`/`secrets.json`/`mcp.json`/`.env`/`.venv/`);
   apenas `.env.example` é versionado.
5. **Smoke de onboarding** reproduzível e EXECUTADO (`docs/onboarding-smoke.md`):
   pacote limpo → `pip install -r requirements.txt -r requirements-dev.txt` →
   `.env` a partir de `.env.example` → suíte verde.

A extração para repo **NOVO** (raiz própria, **SEM** reaproveitar o git history
atual) é **instruída** e **DEFER-HUMAN**: o `<operador>` a executa FORA do pacote
(R-02/R-GIT). A rotação da chave Tavily é fora-de-banda.

---

## Alternativas

### Reaproveitar o histórico git atual
- **Rejeitada:** contém histórico de desenvolvimento; o push seria vazamento
  IRREVERSÍVEL (AT-10). Repo NOVO sem git history é a única opção segura.

### Publicar agora como open-source
- **Rejeitada:** abre superfície de PR/supply-chain (AT-06/AT-10); fora do escopo
  deste passe (só esboço de CI; CI não roda em servidor aqui).

### Mover o split `engine/helpers/requirements*` para o top-level (deletando o antigo)
- **Rejeitada:** docs (README/MANUAL) e o smoke histórico referenciam o path antigo;
  consolidar net-aditivo (top-level como SSOT de instalação, split como espelho)
  evita quebra sem perder a SSOT.

---

## Invariantes

- **INV-045-01** — As deps de runtime são FIXADAS no `pyproject.toml` e no
  `requirements.txt` top-level (supply-chain — RS-SUP-001).
- **INV-045-02** — A config de build (`pyproject`) NÃO afeta o runtime nem a suíte;
  o gate de release invoca `pytest -c engine/pytest.ini` (R-01).
- **INV-045-03** — O `.gitignore` bloqueia segredos; **apenas** `.env.example` é
  versionado (verificado por `git check-ignore`).
- **INV-045-04** — A extração para repo NOVO (sem git history) e a rotação de chave
  são DEFER-HUMAN (`<operador>`, fora do pacote — R-02/R-GIT).

---

## Consequências positivas

- Pacote instalável e reproduzível (smoke de onboarding verde).
- `.gitignore` bloqueia segredos; deps fixadas (supply-chain endurecida).
- CI (esboço) executa a suíte + as fitness-functions de governança.

---

## Consequências negativas

- A extração de repo novo é DEFER-HUMAN (não automatizada neste passe).
- O CI fica em esboço (não roda em servidor neste passe).
- Há duas superfícies de `requirements` (top-level SSOT + split-espelho) até uma
  consolidação física futura — convivência consciente.

---

## Custo PD

- **Estimado:** ~1 sessão (pyproject + requirements + CI esboço + `.gitignore` +
  smoke).
- **Real (v5.3.0):** MB-09 — `pyproject.toml` + `requirements.txt`/`-dev.txt`
  top-level + `.github/workflows/ci.yml` + `.gitignore` endurecido +
  `docs/onboarding-smoke.md`; smoke EXECUTADO (deps resolvem; comando-gate 1034/31
  verde; só `.env.example` versionado). Suíte inalterada (distribuição não é runtime).
  Canonização Nygard em MB-10 = custo marginal.

---

## Rollback

1. Remover `pyproject.toml`/`requirements` top-level/`ci.yml` (reverte ao split
   histórico; desencorajado — perde a instalabilidade).
2. Decisão registrada em `CHANGELOG.md`.

---

## Critério de revisão

Revisar quando o pacote for de fato publicado: ativar CI real, assinatura de
releases, avaliar as 6 CVE do `.venv` que estão DEFER-HUMAN, e consolidar fisicamente
o `requirements` (remover o split-espelho sob R-DEL).

---

*ADR canonizado por: `04-Executor-Agent` em Bloco MB-10 — Pipeline A+ v5.3.0. Decisão tomada e implementada na v5.3.0 (MB-09, AUTORIZACAO-#04-C); fonte de precedência = `implementation-log-higiene-distribuicao-self-contained.md` (SSOT).*
