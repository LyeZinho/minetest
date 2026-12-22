"""JSON grids (StructureDump) -> one sheet per structure with its layered views.

usage: render_layers.py <json_dir> <out_dir> [--views exterior,back,no_roof,no_walls,open,interior,storeys]
                                             [--pad 2] [--tile 24] [--cols 4]

Each structure gets `<name>/<view>.png` and `<name>.png`, the sheet of all its views:

  exterior   the building from the side of its door
  back       the same from behind
  no_roof    the roof off, the walls standing
  no_walls   the walls off, the roof and the inside left
  open       a doll's house: the roof off and the two walls towards the camera
  interior   only the floors and what stands on them
  storeys    one picture per storey, seen from above with all that is over it taken off

The roof and the walls are told by what the generator made each cell for (`roles` in the dump),
so the JSON must come from the current StructureDump.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from citymustgrow_preview_renderer import (BlockTextureMapper, ResourcePackTextures, expand_shapes, layers,
                                           render_isometric, rotate_y)

ROOT = Path(__file__).resolve().parent.parent
# which rotation shows the wall the door is in, on the camera's side
TURNS = {"SOUTH": 0, "EAST": 0, "NORTH": 2, "WEST": 2}
ALL = "exterior,back,no_roof,no_walls,open,interior,storeys"
BACKGROUND = (54, 57, 63)
FONT = ImageFont.load_default(size=20)
BAND = 30

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("src", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--views", default=ALL)
parser.add_argument("--pad", type=int, default=2)
parser.add_argument("--tile", type=int, default=24)
parser.add_argument("--cols", type=int, default=4)
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)

mapper = BlockTextureMapper()
textures = ResourcePackTextures(ROOT / "texturepacks" / "VanillaXBR - 1.21.3.zip", tile_size=args.tile)


def padded(data):
    """The dump's blocks, roles and indoor cells on a ring of grass `pad` wide."""
    w, h, d, pad = data["width"], data["height"], data["depth"], args.pad
    shape = (h, d + 2 * pad, w + 2 * pad)
    grid = np.full(shape, "", dtype=object)
    roles = np.full(shape, "OUTSIDE", dtype=object)
    indoors = np.zeros(shape, dtype=bool)
    grid[0, :, :] = "minecraft:grass_block"
    roles[0, :, :] = "GROUND"
    inner = (slice(None), slice(pad, pad + d), slice(pad, pad + w))
    blocks = np.array(data["grid"], dtype=object)
    cells = np.array(data["roles"], dtype=object)
    filled = (blocks != "") & (blocks != "minecraft:air")
    grid[inner] = np.where(filled, blocks, grid[inner])
    # the lot's own bottom layer is land where the generator left it alone
    grid[0][inner[1:]] = np.where(filled[0], blocks[0], "minecraft:grass_block")
    roles[inner] = np.where(filled, cells, "OUTSIDE")
    roles[0][inner[1:]] = np.where(filled[0], cells[0], "GROUND")
    for x, y, z in data["indoors"]:
        indoors[y, z + pad, x + pad] = True
    return grid, roles, indoors


def picture(grid, mask, turns):
    shown = layers.without(grid, mask)
    return render_isometric(rotate_y(expand_shapes(shown), turns), mapper, textures, tile_size=args.tile, subdiv=2)


def sheet(name, tiles, path):
    cols = min(args.cols, len(tiles))
    cell_w = max(i.width for _, i in tiles)
    cell_h = max(i.height for _, i in tiles) + BAND
    rows = (len(tiles) + cols - 1) // cols
    out = Image.new("RGB", (cols * cell_w, rows * cell_h + BAND), BACKGROUND)
    draw = ImageDraw.Draw(out)
    draw.text((8, 4), name, fill=(255, 220, 130), font=FONT)
    for n, (label, img) in enumerate(tiles):
        x, y = (n % cols) * cell_w, BAND + (n // cols) * cell_h
        out.paste(img.convert("RGB"), (x + (cell_w - img.width) // 2, y + BAND))
        draw.text((x + 8, y + 4), label, fill=(255, 255, 255), font=FONT)
    out.save(path)
    return out


wanted = [v.strip() for v in args.views.split(",") if v.strip()]
count = 0
for f in sorted(args.src.glob("*.json")):
    data = json.loads(f.read_text())
    if "roles" not in data:
        print("SKIP", f.stem, "(no roles: dump it again with the current StructureDump)")
        continue
    grid, roles, indoors = padded(data)
    furniture = frozenset(data.get("furniture", ()))
    front = TURNS[data["front"]]
    tiles = []
    for view in wanted:
        if view == "back":
            turns = (front + 2) % 4
            tiles.append(("back", picture(grid, layers.hidden(roles, indoors, "exterior"), turns)))
        elif view == "storeys":
            for n in range(len(layers.storeys(roles))):
                mask = layers.hidden(roles, indoors, "storey", front, furniture, storey=n)
                tiles.append((f"storey {n}", picture(grid, mask, front)))
        else:
            tiles.append((view, picture(grid, layers.hidden(roles, indoors, view, front, furniture), front)))
    folder = args.out / f.stem
    folder.mkdir(exist_ok=True)
    for label, img in tiles:
        img.save(folder / (label.replace(" ", "_") + ".png"))
    out = sheet(f.stem, tiles, args.out / (f.stem + ".png"))
    count += 1
    print("WROTE", f.stem, out.size, [label for label, _ in tiles])

if textures.missing_names:
    print("missing textures:", sorted(textures.missing_names))
print(count, "structures")
