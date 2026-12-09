# minetest (nome histórico — não depende de Minetest/Luanti nem de Minecraft)

Ferramenta de desenvolvimento do City Must Grow: testa e pré-visualiza construções (geradas
pelo gerador procedural ou importadas) a partir dos ficheiros `.schem` (Sponge Schematic v3,
o formato do WorldEdit/FAWE), de forma 100% independente — não corre o Minecraft, não precisa
de nenhuma engine de jogo instalada. Um agente pode gerar dezenas/centenas de construções e
pedir uma vista de cada uma via MCP sem nunca abrir um jogo.

Arquitetura completa: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
Decisão de origem (no repo principal `city-must-grow`):
`docs/decisions/building-schema-and-preview-tool.md`.

## O que faz

- Lê/escreve/valida ficheiros `.schem` (`schema/`).
- Renderiza uma vista isométrica/ortográfica simplificada (cores sólidas por bloco, sem
  texturas nem luz) de um `.schem` para PNG — só para validar forma e encaixe, não estética
  (`renderer/`).
- Expõe tudo isto por um servidor MCP standalone (`server/`), para qualquer agente/script ligar.

## Quick start

```
python3 -m venv .venv && source .venv/bin/activate
pip install -e schema -e renderer -e server
pytest schema renderer server
```

## Servidor MCP

```
python -m citymustgrow_preview_server
```

Tools: `validate_schematic`, `load_schematic`, `set_camera`, `render`, `list_colors`.
Ver `docs/ARCHITECTURE.md` secção 4 para os contratos exatos.
