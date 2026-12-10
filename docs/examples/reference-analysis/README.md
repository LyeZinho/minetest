# Análise de referência externa (não usada como ativo do mod)

Renders produzidos a partir de um `.schem` de terceiros trazido pelo utilizador só para análise
de princípios de desenho (massa em patamares, treliça, vegetação integrada, acento vertical) —
ver `docs/decisions/procedural-structure-generator-visual-quality.md` (repo `city-must-grow`),
secção 2. O `.schem` original **não está neste repositório** e não é importado nem copiado no
mod; só os PNGs analisados ficam aqui como evidência do diagnóstico.

- `overview.png` — a sequência completa (8 torres/pavilhões), vista geral.
- `tiered-tower-closeup.png` — duas torres em detalhe: massa em patamares, treliça de
  postes/vigas com vão vazio, vegetação integrada, acento vertical fino.
- `tower_00_x0.png` a `tower_07_x315.png` — cada uma das 8 torres/pavilhões, isolada e com zoom
  (recortes de ~45 blocos de largura ao longo do eixo X da estrutura original, `scale=2.0`).
  Mostram com mais detalhe o padrão de **treliça em diamante** (paredes feitas de prancha em
  xadrez diagonal com vão vazio, não um bloco sólido), terraços/varandas com vasos de flores,
  e escadas exteriores ligando os patamares.
- `interior_cutaway_x100.png` — vista de corte (telhado e paredes próximas removidas via
  `cutaway(top=10, near=2)`) de duas torres, mostrando o interior: plataforma de madeira,
  jardim/canteiro no meio do piso, estrutura em patamares vista por dentro.

Geradas com `citymustgrow_preview_renderer.render_isometric` sobre recortes em X do `.schem`
original (lido com `sponge_schematic.read_schem`, que já suporta v1/v2/v3).
