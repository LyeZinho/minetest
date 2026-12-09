"""Converts a SpongeSchematic (flat palette-indexed array) into a (height,
length, width) numpy array of block-id strings, the shape `iso_render`
expects."""
from __future__ import annotations

import numpy as np
from sponge_schematic import SpongeSchematic


def schematic_to_grid(schematic: SpongeSchematic) -> np.ndarray:
    inverse = schematic.inverse_palette()
    grid = np.empty((schematic.height, schematic.length, schematic.width), dtype=object)
    for y in range(schematic.height):
        for z in range(schematic.length):
            for x in range(schematic.width):
                idx = schematic.blocks[schematic.index_of(x, y, z)]
                grid[y, z, x] = inverse.get(idx, "")
    return grid
