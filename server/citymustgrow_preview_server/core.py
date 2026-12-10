"""Core, framework-free operations backing the MCP tools. Kept separate from
`server.py` (the MCP wiring) so they're trivially unit-testable without an
MCP client/transport in the loop.
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import numpy as np

from citymustgrow_preview_renderer import (
    BlockTextureMapper,
    ResourcePackTextures,
    cutaway,
    expand_shapes,
    render_isometric,
    rotate_y,
    schematic_to_grid,
)
from sponge_schematic import SchematicError, read_schem
from sponge_schematic import validate as validate_schematic_structure

VIEW_ANGLES = {"n": 0, "e": 1, "s": 2, "w": 3}
DEFAULT_TILE_SIZE = 48


class PreviewSession:
    """Holds one loaded schematic + the texture resources needed to render it.
    One process can hold several sessions (keyed by session_id) at once, so an
    agent can compare multiple candidate structures side by side."""

    def __init__(self, texture_pack_path: str | Path, tile_size: int = DEFAULT_TILE_SIZE):
        self._mapper = BlockTextureMapper()
        self._textures = ResourcePackTextures(texture_pack_path, tile_size=tile_size)
        self._tile_size = tile_size
        self._grids: dict[str, np.ndarray] = {}

    def validate_schematic(self, path: str) -> dict[str, Any]:
        try:
            schematic = read_schem(path)
        except (SchematicError, OSError) as exc:
            return {"valid": False, "errors": [str(exc)]}
        problems = validate_schematic_structure(schematic)
        return {
            "valid": not problems,
            "errors": problems,
            "width": schematic.width,
            "height": schematic.height,
            "length": schematic.length,
            "palette_size": len(schematic.palette),
        }

    def load_schematic(self, path: str) -> dict[str, Any]:
        schematic = read_schem(path)
        problems = validate_schematic_structure(schematic)
        if problems:
            raise SchematicError("; ".join(problems))
        session_id = uuid.uuid4().hex[:12]
        self._grids[session_id] = schematic_to_grid(schematic)
        return {
            "session_id": session_id,
            "width": schematic.width,
            "height": schematic.height,
            "length": schematic.length,
        }

    def render(
        self,
        session_id: str,
        angle: str,
        out_path: str,
        scale: float = 1.0,
        cutaway_roof: int = 0,
        cutaway_walls: int = 0,
    ) -> dict[str, Any]:
        if session_id not in self._grids:
            raise KeyError(f"unknown session_id {session_id!r}; call load_schematic first")
        if angle not in VIEW_ANGLES:
            raise ValueError(f"angle must be one of {sorted(VIEW_ANGLES)}, got {angle!r}")
        # Half-block resolution, so stairs and slabs show their shape (a roof reads as a slope).
        grid = rotate_y(expand_shapes(self._grids[session_id]), VIEW_ANGLES[angle])
        grid = cutaway(grid, top=2 * cutaway_roof, near=2 * cutaway_walls)
        image = render_isometric(grid, self._mapper, self._textures, tile_size=self._tile_size, scale=scale, subdiv=2)
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        image.save(out)
        missing = sorted(self._textures.missing_names)
        return {"path": str(out), "width": image.width, "height": image.height, "missing_textures": missing}

    def forget(self, session_id: str) -> bool:
        return self._grids.pop(session_id, None) is not None
