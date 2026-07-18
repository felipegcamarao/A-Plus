# Obsidian Setup — Pipeline A+ v4.5.0 (quick-start ≤10 min)

> Camada de visualização **read-mostly** sobre `./`.
> Obsidian é **LENTE, não SSOT** ([[ADR-032]]). O `.md` no disco + git +
> `memory_writer` continuam sendo a fonte única de verdade.
> Detalhes operacionais completos: **MANUAL §18 — Camada Obsidian**.

---

## 1. Pré-requisito

- **Obsidian Desktop ≥ 1.5.0** — download: <https://obsidian.md/download> (PR-07).
- O vault é o próprio workspace versionado; nada a instalar via pip (config é JSON/Markdown puro).

## 2. Abrir o vault

1. `git clone` (ou abrir a pasta já clonada) `./`.
2. Obsidian Desktop → **Open folder as vault** → selecione `./`.
3. Aceite o prompt **"Turn on community plugins"** (Settings → Community plugins).

A pasta `.obsidian/` já vem versionada: 7 plugins core habilitados
(graph / backlink / tag-pane / templates / outline / global-search / page-preview).

## 3. Instalar os 3 plugins community (whitelist ESTRITA — 1 comando cada)

> **GR-45-01** — cada plugin é instalável via 1 comando `obsidian://show-plugin`.
> Cole no navegador (com Obsidian aberto) ou em Settings → Community plugins → Browse.

| Plugin | Versão mínima | Comando 1-click |
|---|---|---|
| **Dataview** | ≥ 0.5.67 | `obsidian://show-plugin?id=dataview` |
| **Templater** | ≥ 2.0 | `obsidian://show-plugin?id=templater-obsidian` |
| **Tag Wrangler** | estável | `obsidian://show-plugin?id=tag-wrangler` |

Após instalar e habilitar os 3, `.obsidian/community-plugins.json` deve listar
exatamente: `["dataview", "templater-obsidian", "tag-wrangler"]`.

> ⚠️ **Whitelist ESTRITA** ([[ADR-032]] INV-032-03): qualquer plugin fora desta
> lista exige um ADR explícito.

## 4. Pinning SHA-256 (mitiga R-05 — release malicioso)

Após instalar os 3 plugins, compute os hashes reais e preencha
`.obsidian/community-plugins-checksums.json` (os campos vêm como
`TBD-OPERATOR-POST-INSTALL`):

```python
import hashlib, json, pathlib
data = {}
for p in pathlib.Path('.obsidian/plugins').iterdir():
    if not p.is_dir():
        continue
    manifest = json.load((p / 'manifest.json').open(encoding='utf-8'))
    data[p.name] = {
        'version': manifest['version'],
        'sha256_main_js': hashlib.sha256((p / 'main.js').read_bytes()).hexdigest(),
        'sha256_manifest_json': hashlib.sha256((p / 'manifest.json').read_bytes()).hexdigest(),
    }
print(json.dumps(data, indent=2, ensure_ascii=False))
```

Re-executar o snippet em sessões futuras detecta drift de hash → downgrade
imediato para a versão pinada se divergir.

## 5. Verificações pós-setup (greps canônicos)

```bash
# RS-PA-006 — Dataview JS PROIBIDO
grep -E '"enableDataviewJs"\s*:\s*false' .obsidian/plugins/dataview/data.json   # 1 match

# RS-PA-007 — .obsidiansyncignore com 6 patterns literais
wc -l .obsidiansyncignore                                                        # 6

# 7 plugins core habilitados
grep -Ec '"(graph|backlink|tag-pane|templates|outline|global-search|page-preview)": true' .obsidian/core-plugins.json
```

## 6. Próximos passos

- Abra **`_DASHBOARD.md`** na raiz (6 queries Dataview navegáveis — Bloco 11).
- Navegue o **Graph view** (`Ctrl+G`) para descobrir relações ADR ↔ RS ↔ WF.
- Use os **Templates Templater** em `Templates/` para capturar artefatos
  canônicos (passaporte / escopo / threat-model / sub-plano / retrospective —
  Bloco 10). Veja `Templates/_VALIDATE_HOOKS.md`.
- Convenção de **wikilinks** `[[ADR-NNN]]` / `[[RS-NNN]]` / `[[WF-NN]]` para
  novos artefatos ([[ADR-033]] — MANUAL §18.7).

---

*Documentação relacionada:* MANUAL §18 (detalhes + troubleshooting) · [[ADR-032]] (Obsidian LENTE) · [[ADR-033]] (wikilinks opt-in).
