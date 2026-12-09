"""Standalone MCP server: schema validation + isometric textured preview
rendering of City Must Grow .schem files. No Minecraft/Minetest runtime
dependency — runs anywhere Python + a resource-pack zip are available."""
from __future__ import annotations

import os
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from .core import PreviewSession

DEFAULT_TEXTURE_PACK = Path(__file__).parent.parent.parent / "texturepacks" / "VanillaXBR - 1.21.3.zip"

mcp = MCPServer("citymustgrow-preview")

_texture_pack = Path(os.environ.get("CMG_PREVIEW_TEXTURE_PACK", DEFAULT_TEXTURE_PACK))
_session = PreviewSession(_texture_pack)


@mcp.tool()
def validate_schematic(path: str) -> dict:
    """Validates a Sponge Schematic v3 (.schem) file without loading it for render.
    Returns {valid, errors[], width, height, length, palette_size}."""
    return _session.validate_schematic(path)


@mcp.tool()
def load_schematic(path: str) -> dict:
    """Loads a .schem file into a preview session. Returns {session_id, width,
    height, length}; session_id is required by render()."""
    return _session.load_schematic(path)


@mcp.tool()
def render(
    session_id: str,
    angle: str,
    out_path: str,
    scale: float = 1.0,
    cutaway_roof: int = 0,
    cutaway_walls: int = 0,
) -> dict:
    """Renders an isometric, textured PNG of a loaded schematic.
    angle: one of 'n','e','s','w' (90-degree rotations around the vertical
    axis — there is no free camera, only these 4 fixed views plus whatever the
    schematic's own top face shows).
    scale: zoom multiplier applied to the final image (e.g. 2.0 doubles pixel
    size; pixel-art upscale, stays crisp).
    cutaway_roof: removes this many Y-layers from the top (strips the roof off
    so you can see the floor plan / interior from above).
    cutaway_walls: removes this many rows of blocks nearest the camera on this
    angle (strips the two walls facing you, dollhouse-style, so you can see
    inside the room). Combine with cutaway_roof for a full interior view.
    Returns {path, width, height, missing_textures[]} — a non-empty
    missing_textures means some block id had no curated/guessed texture and
    was drawn with the magenta/black placeholder, review the mapping."""
    return _session.render(session_id, angle, out_path, scale=scale, cutaway_roof=cutaway_roof,
                            cutaway_walls=cutaway_walls)


@mcp.tool()
def forget_schematic(session_id: str) -> dict:
    """Frees a loaded schematic's in-memory grid. Returns {freed: bool}."""
    return {"freed": _session.forget(session_id)}


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
