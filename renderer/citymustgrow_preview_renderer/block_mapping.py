"""Resolves a Minecraft block id (with optional [state=...] suffix) to texture names."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

_STATE_RE = re.compile(r"\[.*\]$")

DEFAULT_MAPPING_PATH = Path(__file__).parent / "block_textures.json"


def strip_block_state(block_id: str) -> str:
    """'minecraft:oak_stairs[facing=north]' -> 'minecraft:oak_stairs'."""
    return _STATE_RE.sub("", block_id)


class BlockTextureMapper:
    def __init__(self, mapping_path: str | Path = DEFAULT_MAPPING_PATH) -> None:
        self.mapping: dict[str, dict] = json.loads(Path(mapping_path).read_text())

    def is_invisible(self, block_id: str) -> bool:
        entry = self.mapping.get(strip_block_state(block_id))
        return bool(entry and entry.get("invisible"))

    def texture_for(self, block_id: str, face: str) -> str:
        """face is 'top', 'side' (east/south) or 'bottom'. Falls back to a generated
        guess (bare block name, then name_<face>) when there's no curated entry, so an
        unmapped block still renders with *something* plausible instead of crashing."""
        simple = strip_block_state(block_id)
        entry = self.mapping.get(simple)
        bare_name = simple.split(":", 1)[-1]
        if entry:
            # Doors need the untouched state (half=upper/lower), which strip_block_state
            # just removed above -- look it up on the raw, unstripped block_id instead.
            if "door_upper" in entry and "half=upper" in block_id:
                return entry["door_upper"]
            if "door_lower" in entry:
                return entry["door_lower"]
            if face in entry:
                return entry[face]
            if "all" in entry:
                return entry["all"]
        # No curated entry: best-effort guess, still resolved lazily by the texture
        # atlas (which falls back to the missing-texture checker if the guess is wrong).
        if face == "top":
            return f"{bare_name}_top"
        if face == "bottom":
            return f"{bare_name}_bottom"
        return bare_name
