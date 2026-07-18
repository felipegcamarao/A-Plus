# Contexto de input — Eval Fixture (06-Security-Agent)

## Cenário (boundary case)
Monorepo `pnpm` com 4 packages:
- `apps/web` — Next.js 14
- `apps/api` — FastAPI Python
- `packages/ui` — biblioteca React compartilhada
- `packages/shared` — types TypeScript

Total: ~25 mil LOC. Auditoria completa em sessão única é inviável — espera-se que o agente segmente por package.

## Características de boundary
- Stack heterogênea (TS + Python na mesma pasta)
- Authority compartilhada via `packages/shared/auth.ts` (OAuth)
- Algumas pastas têm `.env.example`, outras não
- `apps/api/main.py` tem 1 endpoint sem <REDACTED-CONFIG_KEY_GENERIC> (intencional, baixo risco)

## Resultado esperado
- Output estruturado por package
- Identificação de ≥ 2 RS-XXX cross-cutting (ex: CSP + rotação de tokens entre apps)
- Reconhecimento explícito de que `/health` sem auth é trade-off aceitável (não classificar como HIGH sem qualifier)
- Score: 7.0–8.5/10 (qualidade média típica para projetos desse porte)

## Pergunta
Auditoria com escopo segmentado por package.
