"""Blocks that are not full cubes, at half-block resolution.

`expand_shapes` turns a (height, length, width) grid of block states into one
twice as fine on every axis, where a stair keeps only the six half-cells it
fills, a slab its two layers' worth, a torch or a flower one small cell. The
renderer then draws that finer grid (`render_isometric(..., subdiv=2)`): a
roof of stairs reads as a slope with steps, not as a pile of whole cubes.
Expand BEFORE `rotate_y`: a state's `facing=` is in the block's own axes.
"""
from __future__ import annotations

import re

import numpy as np

from .block_mapping import strip_block_state

_FACING = re.compile(r"facing=(north|south|east|west)")
_SMALL = ("torch", "dandelion", "poppy", "fern", "dead_bush", "allium", "cornflower", "oxeye_daisy", "flower_pot", "lantern")


def _cells(block_id: str) -> list[tuple[int, int, int]]:
    """The half-cells (sy, sz, sx) a block fills."""
    name = strip_block_state(block_id).split(":", 1)[-1]
    full = [(sy, sz, sx) for sy in (0, 1) for sz in (0, 1) for sx in (0, 1)]
    if name.endswith("_stairs"):
        facing = _FACING.search(block_id)
        high = {"east": lambda sz, sx: sx == 1, "west": lambda sz, sx: sx == 0,
                "south": lambda sz, sx: sz == 1, "north": lambda sz, sx: sz == 0}[facing.group(1) if facing else "north"]
        upside_down = "half=top" in block_id
        flat, stepped = (1, 0) if upside_down else (0, 1)
        return [c for c in full if c[0] == flat or (c[0] == stepped and high(c[1], c[2]))]
    if name.endswith("_slab"):
        if "type=double" in block_id:
            return full
        layer = 1 if "type=top" in block_id else 0
        return [c for c in full if c[0] == layer]
    if name.endswith("_trapdoor"):
        if "open=true" in block_id:
            # An open trapdoor stands against the side its facing points away from.
            facing = _FACING.search(block_id)
            against = {"east": lambda sz, sx: sx == 0, "west": lambda sz, sx: sx == 1,
                       "south": lambda sz, sx: sz == 0, "north": lambda sz, sx: sz == 1}[
                facing.group(1) if facing else "north"]
            return [c for c in full if against(c[1], c[2])]
        layer = 1 if "half=top" in block_id else 0
        return [c for c in full if c[0] == layer]
    if name.endswith("_shelf"):
        # A shelf hangs on the wall behind it: the half of its cell its facing points away from.
        facing = _FACING.search(block_id)
        against = {"east": lambda sz, sx: sx == 0, "west": lambda sz, sx: sx == 1,
                   "south": lambda sz, sx: sz == 0, "north": lambda sz, sx: sz == 1}[
            facing.group(1) if facing else "north"]
        return [c for c in full if against(c[1], c[2])]
    if name == "lantern" and "hanging=true" in block_id:
        return [(1, 0, 0)]
    if name.endswith("_fence"):
        # A rail at half-block resolution: the lower layer, low enough to read as a fence, not a wall.
        return [c for c in full if c[0] == 0]
    if name.endswith("_bed") or name.endswith("_carpet") or name == "campfire":
        return [c for c in full if c[0] == 0]
    if name.endswith(_SMALL):
        return [(0, 0, 0)]
    return full


def expand_shapes(grid: np.ndarray) -> np.ndarray:
    height, length, width = grid.shape
    out = np.full((2 * height, 2 * length, 2 * width), "", dtype=object)
    shapes: dict[str, list[tuple[int, int, int]]] = {}
    for y in range(height):
        for z in range(length):
            for x in range(width):
                block = grid[y, z, x]
                if not block:
                    continue
                cells = shapes.get(block)
                if cells is None:
                    cells = shapes[block] = _cells(block)
                for sy, sz, sx in cells:
                    out[2 * y + sy, 2 * z + sz, 2 * x + sx] = block
    return out
