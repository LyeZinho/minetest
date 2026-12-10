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
        self._cache[texture_name] = img
        return img

    def close(self) -> None:
        self._zip.close()
