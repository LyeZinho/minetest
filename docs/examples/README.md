# Exemplos: casas reais do gerador procedural (Fase 6)

Renderizadas a partir do `HouseGenerator` do mod (core, pure-Java, sem Minecraft a correr),
extraídas via `core.structure.Structures.generate(recipe)` + `Emission.of(plan, palette)`,
convertidas para `.schem` e renderizadas com `renderer/`. Confirma o pipeline ponta-a-ponta:
gerador → `.schem` → PNG texturado, com 0 texturas em falta.

| Ficheiro | Receita |
|---|---|
| `house_7x9_oak_s.png` / `_e.png` | `citymustgrow:generated/house/v1/7x9/oak/0000000000c0ffee` |
| `house_5x5_spruce_n.png` | `citymustgrow:generated/house/v1/5x5/spruce/000000000000002a` |
| `house_11x13_dark_oak_e.png` | `citymustgrow:generated/house/v1/11x13/dark_oak/000000000012d687` |
| `house_9x7_birch_s.png` | `citymustgrow:generated/house/v1/9x7/birch/00000000000003e7` |
| `house_13x9_acacia_w.png` | `citymustgrow:generated/house/v1/13x9/acacia/0000000000000309` |

Todas mostram chão de cobblestone (a `PLINTH`), paredes/telhado na madeira da paleta, postes de
canto em tronco, porta visível (textura por metade, `half=upper`/`half=lower`) e o terreno à
volta nivelado a `minecraft:dirt` (os `Placement.Kind.FILL` do `LotPlanner`).

Limitações conhecidas destes exemplos: camas (`white_bed`) não têm textura de bloco no
Minecraft (são um modelo de entidade); aproximadas por lã branca. Ver
`docs/decisions/building-schema-and-preview-tool.md` (repo `city-must-grow`) secção 5.
