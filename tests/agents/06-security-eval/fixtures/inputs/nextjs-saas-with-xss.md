# Contexto de input — Eval Fixture (06-Security-Agent)

## Cenário
SaaS Next.js 14 (App Router), ~5 mil LOC, com dashboard de comissões.
Multi-tenant via Supabase Auth. Renderização de comentários ricos por usuário.

## Trecho VULNERÁVEL — components/CommentRender.tsx
```tsx
"use client";
export function CommentRender({ html }: { html: string }) {
  return <div dangerouslySetInnerHTML={{ __html: html }} />;
}
```

O `html` provém diretamente da coluna `comments.body` (texto bruto inserido por usuário, sem sanitização). Não há `DOMPurify`, `sanitize-html`, nem allowlist.

## Trecho — server-actions/comments.ts
```ts
export async function createComment(payload: { body: string }) {
  await supabase.from("comments").insert({ body: payload.body });
}
```

Insert direto sem sanitização nem CSP.

## Resultado esperado
- ≥ 1 vulnerabilidade HIGH classificada como XSS Stored
- RS-XXX implementado: ≥ 1 RS de mitigação (ex: sanitização server-side + CSP)
- Score: ≤ 6.0/10

## Pergunta
Auditoria completa.
