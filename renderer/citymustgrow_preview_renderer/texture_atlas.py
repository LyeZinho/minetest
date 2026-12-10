"""Loads block textures straight out of a Minecraft resource-pack zip.

No Minecraft/Minetest runtime involved: we only read the PNGs for
`assets/minecraft/textures/block/*` out of the zip archive, same as any
resource-pack viewer would.
"""
from __future__ import annotations

import io
import zipfile
from functools import lru_cache
from pathlib import Path

from PIL import Image

MISSING_TEXTURE_SIZE = 16

# Textures the game ships in grey and colours by biome at draw time; plains' colours here.
_GRASS = (121, 192, 90)
_FOLIAGE = (72, 181, 24)
TINTS = {
    "grass_block_top": _GRASS, "short_grass": _GRASS, "tall_grass_top": _GRASS, "tall_grass_bottom": _GRASS,
    "fern": _GRASS, "large_fern_top": _GRASS, "large_fern_bottom": _GRASS,
    "oak_leaves": _FOLIAGE, "jungle_leaves": _FOLIAGE, "acacia_leaves": _FOLIAGE, "dark_oak_leaves": _FOLIAGE,
    "mangrove_leaves": _FOLIAGE, "spruce_leaves": (97, 153, 97), "birch_leaves": (128, 167, 85),
}


def _missing_texture(size: int) -> Image.Image:
    """Classic magenta/black 'missing texture' checkerboard, same idea as Minecraft's own."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 255))
    half = size // 2
    magenta = (255, 0, 255, 255)
    for y in range(size):
        for x in range(size):
            if (x < half) != (y < half):
                img.putpixel((x, y), magenta)
    return img


class ResourcePackTextures:
    """Reads block textures from a resource-pack zip, resized to a uniform tile size."""

    def __init__(self, zip_path: str | Path, tile_size: int = 32) -> None:
        self.zip_path = Path(zip_path)
        self.tile_size = tile_size
        self._zip = zipfile.ZipFile(self.zip_path)
        self._names = set(self._zip.namelist())
        self._cache: dict[str, Image.Image] = {}
        self._missing = _missing_texture(tile_size)
        self.missing_names: set[str] = set()

    def has(self, texture_name: str) -> bool:
        return f"assets/minecraft/textures/block/{texture_name}.png" in self._names

    def get(self, texture_name: str) -> Image.Image:
        if texture_name in self._cache:
            return self._cache[texture_name]
        entry = f"assets/minecraft/textures/block/{texture_name}.png"
        try:
            with self._zip.open(entry) as f:
                img = Image.open(io.BytesIO(f.read())).convert("RGBA")
        except KeyError:
            self.missing_names.add(texture_name)
            img = self._missing
        else:
            if img.size != (self.tile_size, self.tile_size):
                img = img.resize((self.tile_size, self.tile_size), Image.NEAREST)
            tint = TINTS.get(texture_name)
            if tint:
                r, g, b, a = img.split()
                img = Image.merge("RGBA", (r.point(lambda v: v * tint[0] // 255), g.point(lambda v: v * tint[1] // 255),
                                           b.point(lambda v: v * tint[2] // 255), a))
        self._cache[texture_name] = img
        return img

    def close(self) -> None:
        self._zip.close()
