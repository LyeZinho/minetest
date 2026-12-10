"""Resolves a Minecraft block id (with optional [state=...] suffix) to texture names."""
from __future__ import annotations

import json
import re
from pathlib import Path

_STATE_RE = re.compile(r"\[.*\]$")

DEFAULT_MAPPING_PATH = Path(__file__).parent / "block_textures.json"

# Shapes whose texture is normally just the parent block's plain texture
# (a wall/slab/stairs/fence of stone looks like stone up close) -- tried
# before giving up and falling back to a bare guess of the full name.
_DERIVED_SUFFIXES = (
    "_wall_sign", "_hanging_sign", "_pressure_plate", "_fence_gate",
    "_trapdoor", "_stairs", "_button", "_fence", "_wall", "_slab", "_sign",
)


def strip_block_state(block_id: str) -> str:
    """'minecraft:oak_stairs[facing=north]' -> 'minecraft:oak_stairs'."""
    return _STATE_RE.sub("", block_id)


class BlockTextureMapper:
    def __init__(self, mapping_path: str | Path = DEFAULT_MAPPING_PATH) -> None:
        self.mapping: dict[str, dict] = json.loads(Path(mapping_path).read_text())

    def is_invisible(self, block_id: str) -> bool:
        entry = self.mapping.get(strip_block_state(block_id))
        return bool(entry and entry.get("invisible"))

    def texture_for(self, block_id: str, face: str, textures=None) -> str:
        """face is 'top', 'side' (east/south) or 'bottom'. `textures`, if given
        (a ResourcePackTextures), lets unmapped blocks probe the zip for the
        most plausible existing texture instead of guessing blind; without it
        this falls back to the bare block name and lets the atlas report a
        miss (still correct, just more 'missing_textures' noise)."""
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
        return self._guess(bare_name, face, textures)

    def _guess(self, bare_name: str, face: str, textures) -> str:
        if textures is None:
            # No atlas to probe: keep the old behaviour (face-suffixed guess).
            if face == "top":
                return f"{bare_name}_top"
            if face == "bottom":
                return f"{bare_name}_bottom"
            return bare_name

        candidates = [bare_name]
        if face == "top":
            candidates.insert(0, f"{bare_name}_top")
        elif face == "bottom":
            candidates.insert(0, f"{bare_name}_bottom")
        else:
            candidates.insert(0, f"{bare_name}_side")
        for name in candidates:
            if textures.has(name):
                return name

        for suffix in _DERIVED_SUFFIXES:
            if bare_name.endswith(suffix):
                base = bare_name[: -len(suffix)]
                found = self._guess(base, face, textures)
                if textures.has(found):
                    return found

        # Last resort: some blocks (tall 2-cell plants, bark-all logs) only ever
        # have a _top/_bottom texture, never a face-matched or bare one.
        for name in (f"{bare_name}_top", f"{bare_name}_bottom"):
            if textures.has(name):
                return name

        return candidates[0]
