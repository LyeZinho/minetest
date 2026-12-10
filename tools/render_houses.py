"""JSON grids (HouseDump2) -> .schem -> isometric PNGs, plus one contact sheet.

usage: render_houses.py <json_dir> <out_dir> [pad]
`pad` rings each house with that many grass blocks so it is seen standing on land.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from citymustgrow_preview_renderer import (BlockTextureMapper, ResourcePackTextures, expand_shapes,
                                           render_isometric, rotate_y)

ROOT = Path(__file__).resolve().parent.parent
src, out = Path(sys.argv[1]), Path(sys.argv[2])
pad = int(sys.argv[3]) if len(sys.argv) > 3 else 2
out.mkdir(parents=True, exist_ok=True)

mapper = BlockTextureMapper()
textures = ResourcePackTextures(ROOT / "texturepacks" / "VanillaXBR - 1.21.3.zip", tile_size=24)
# which rotation shows the wall the door is in, on the camera's side
TURNS = {"SOUTH": 0, "EAST": 0, "NORTH": 2, "WEST": 2}

tiles = []
for f in sorted(src.glob("*.json")):
    data = json.loads(f.read_text())
    w, h, d = data["width"], data["height"], data["depth"]
    grid = np.full((h, d + 2 * pad, w + 2 * pad), "", dtype=object)
    grid[0, :, :] = "minecraft:grass_block"
    for y in range(h):
        for z in range(d):
            for x in range(w):
                block = data["grid"][y][z][x]
                if block and block != "minecraft:air":
                    grid[y, z + pad, x + pad] = block
                elif y == 0 and block == "":
                    grid[y, z + pad, x + pad] = "minecraft:grass_block"
    img = render_isometric(rotate_y(expand_shapes(grid), TURNS[data["front"]]), mapper, textures, tile_size=24, subdiv=2)
    img.save(out / (f.stem + ".png"))
    tiles.append((f.stem, img))

if textures.missing_names:
    print("missing textures:", sorted(textures.missing_names))

cols = 3
cell_w = max(i.width for _, i in tiles)
cell_h = max(i.height for _, i in tiles) + 20
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (54, 57, 63))
draw = ImageDraw.Draw(sheet)
for n, (name, img) in enumerate(tiles):
    x, y = (n % cols) * cell_w, (n // cols) * cell_h
    sheet.paste(img.convert("RGB"), (x + (cell_w - img.width) // 2, y + 20))
    draw.text((x + 6, y + 4), name.replace("house_", ""), fill=(255, 255, 255))
sheet.save(out / "sheet.png")
print("sheet", sheet.size, len(tiles), "houses")
