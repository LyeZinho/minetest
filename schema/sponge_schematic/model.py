"""Data model for a Sponge Schematic v3 (.schem) in memory."""
from __future__ import annotations

from dataclasses import dataclass, field


class SchematicError(ValueError):
    """Raised for malformed or unsupported schematic data."""


@dataclass
class SpongeSchematic:
    width: int
    height: int
    length: int
    # block id (e.g. "minecraft:oak_planks[axis=y]") -> palette index
    palette: dict[str, int]
    # flat array, one palette index per position, iteration order x fastest,
    # then z, then y (matches the Sponge v3 BlockData layout)
    blocks: list[int]
    data_version: int = 3700
    offset: tuple[int, int, int] = (0, 0, 0)
    block_entities: list[dict] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        expected = self.width * self.height * self.length
        if len(self.blocks) != expected:
            raise SchematicError(
                f"blocks has {len(self.blocks)} entries, expected "
                f"width*height*length={expected} ({self.width}x{self.height}x{self.length})"
            )
        max_index = max(self.palette.values(), default=-1)
        if max_index >= len(self.palette):
            raise SchematicError(
                f"palette index {max_index} out of range for palette of size {len(self.palette)}"
            )
        used = set(self.blocks)
        valid = set(self.palette.values())
        missing = used - valid
        if missing:
            raise SchematicError(f"blocks reference unknown palette indices: {sorted(missing)}")

    def index_of(self, x: int, y: int, z: int) -> int:
        if not (0 <= x < self.width and 0 <= y < self.height and 0 <= z < self.length):
            raise IndexError(f"({x},{y},{z}) out of bounds for {self.width}x{self.height}x{self.length}")
        return (y * self.length + z) * self.width + x

    def block_at(self, x: int, y: int, z: int) -> str:
        """Returns the block state string (e.g. 'minecraft:stone') at a position."""
        palette_index = self.blocks[self.index_of(x, y, z)]
        for name, idx in self.palette.items():
            if idx == palette_index:
                return name
        raise SchematicError(f"no palette entry for index {palette_index}")

    def inverse_palette(self) -> dict[int, str]:
        return {idx: name for name, idx in self.palette.items()}
