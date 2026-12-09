# Arquitetura

Ver também a decisão original: `docs/decisions/building-schema-and-preview-tool.md` no repo
`city-must-grow`. Este documento detalha a implementação deste repositório.

## Componentes

```
minetest/
  schema/                     # pacote Python: Sponge Schematic v3 (ler/escrever/validar)
    sponge_schematic/
      __init__.py
      model.py                 # SpongeSchematic, BlockState, dataclasses
      io.py                    # read_schem / write_schem (NBT via nbtlib)
      validate.py              # validações de estrutura (tamanho, paleta, bounds)
    tests/
  mapping/
    block_to_node.json          # bloco Minecraft -> nó Luanti (curado à mão, cresce sob demanda)
  mod/citymustgrow_preview/     # mod Luanti (servidor): fila de comandos, VoxelManip, câmara
    mod.conf
    init.lua
  server/                      # servidor MCP (Python)
    mcp_server.py
    commands.py                 # escreve/lê a fila de comandos partilhada com o mod
    tests/
```

## 1. Formato `.schem` (Sponge Schematic v3)

NBT comprimido (gzip), estrutura (resumida):

```
Schematic (compound)
  Version: int = 3
  DataVersion: int          # versão de dados do Minecraft de origem
  Width/Height/Length: short
  Offset: int[3]            # opcional, origem relativa
  Blocks (compound)
    Palette (compound)      # "minecraft:oak_planks" -> índice
    BlockStateData (byte[]) # varint por posição, indexando a paleta, ordem Y/Z/X
    BlockEntities (list)    # opcional
```

`schema/sponge_schematic/io.py` lê isto para um `SpongeSchematic` (dataclass: `width, height,
length, palette: dict[str,int], blocks: list[int], block_entities`) e escreve o inverso. Falha
alto e cedo (exceção nomeando o problema) em: versão != 3, dimensões inconsistentes com o
tamanho de `BlockStateData` decodificado, índice de paleta fora de gama.

## 2. Mapeamento de blocos (`mapping/block_to_node.json`)

```json
{
  "minecraft:oak_planks": "default:wood",
  "minecraft:oak_log": "default:tree",
  "minecraft:glass": "default:glass"
}
```

Curado à mão, começa só com os blocos já auditados em
`references/vanilla-template-research.md` do repo principal. O loader (mod) falha com o nome do
bloco em falta em vez de desenhar um nó genérico — mapear mal é pior que falhar.

## 3. Mod `citymustgrow_preview` (servidor Luanti)

`init.lua`, a cada `globalstep` (ou com um intervalo curto, ex. 0.25s):

1. Lista `server/commands/*.json` por ordem de criação (um ficheiro = um comando, apagado
   depois de processado, resultado escrito em `server/results/<id>.json`).
2. Comandos suportados:
   - `clear` — `VoxelManip` a limpar uma área delimitada para `air`.
   - `load_schematic {path, origin}` — recebe já a lista de nós traduzida (o lado Python faz a
     tradução `.schem` → nome de nó Luanti usando o mapeamento; o mod só coloca), em lote via
     `VoxelManip` para ser rápido mesmo em construções grandes.
   - `set_camera {player, pos, yaw, pitch}` — `player:set_pos(pos)`,
     `player:set_look_horizontal(yaw)`, `player:set_look_vertical(pitch)`.
3. Escreve um `ack` em `results/` assim que o comando é aplicado, para o lado Python saber
   quando pode prosseguir (ex. só disparar o screenshot depois do `ack` do `set_camera`).

## 4. Renderização headless e screenshot

Luanti não tem screenshot "do lado do servidor" nem um client com driver nulo que produza
pixels — por isso o pipeline usa um **cliente real** sob **Xvfb**:

1. `Xvfb :99 -screen 0 1280x720x24 &`
2. `minetestserver --world <mundo> --port 30000 &` (com o mod `citymustgrow_preview` ativo)
3. `DISPLAY=:99 luanti --go --address 127.0.0.1 --port 30000 --name agent &` (liga como cliente
   real, renderiza a sério contra o framebuffer virtual; não há janela física nenhures)
4. O servidor MCP escreve `set_camera`, espera o `ack`, depois corre
   `DISPLAY=:99 xdotool search --name luanti key F12` (atalho de screenshot do cliente,
   confirmar o bind em `minetest.conf` do cliente antes de confiar nisto às cegas)
5. Observa a pasta de screenshots do cliente por um PNG novo, copia para o caminho pedido,
   devolve esse caminho na resposta MCP.

## 5. Servidor MCP (`server/mcp_server.py`)

Tools expostas (contrato; implementação liga ao SDK `mcp` do Python):

- `validate_schematic(path) -> {valid, width, height, length, palette_size, errors[]}`
- `load_schematic(path, origin=[0,0,0]) -> {command_id}` — traduz a paleta via
  `mapping/block_to_node.json`, falha com os nomes em falta se algum bloco não tiver mapeamento.
- `set_camera(pos=[x,y,z], yaw, pitch) -> {command_id}`
- `screenshot(out_path) -> {path}` — bloqueante: só devolve depois do PNG existir em disco.
- `clear_world() -> {command_id}`

Cada tool escreve um comando em `server/commands/` e espera (polling curto) o `results/<id>.json`
correspondente, com timeout configurável.

## 6. Limitações conhecidas

- Depende de `luanti`/`minetestserver` instalados (não estavam nesta máquina ao escrever isto).
- O mapeamento é só visual — um nó com a mesma aparência no Luanti pode ter comportamento de
  jogo completamente diferente; irrelevante para pré-visualização, mas não usar isto como
  simulação de jogo.
- A automação do screenshot depende do bind de teclado do cliente continuar em F12.
