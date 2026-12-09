"""Structural validation beyond what the dataclass already enforces."""
from __future__ import annotations

from .model import SchematicError, SpongeSchematic

MAX_DIMENSION = 65535  # Sponge v3 stores Width/Height/Length as unsigned shorts


def validate(schematic: SpongeSchematic) -> list[str]:
    """Returns a list of problems (empty = valid). Never raises."""
    problems: list[str] = []
    for name, value in (("width", schematic.width), ("height", schematic.height), ("length", schematic.length)):
        if value <= 0:
            problems.append(f"{name} must be positive, got {value}")
        elif value > MAX_DIMENSION:
            problems.append(f"{name}={value} exceeds max {MAX_DIMENSION}")
    if not schematic.palette:
        problems.append("palette is empty")
    expected_len = schematic.width * schematic.height * schematic.length
    if len(schematic.blocks) != expected_len:
        problems.append(f"blocks length {len(schematic.blocks)} != width*height*length {expected_len}")
    valid_indices = set(schematic.palette.values())
    bad = sorted({b for b in schematic.blocks if b not in valid_indices})
    if bad:
        problems.append(f"block indices not in palette: {bad[:10]}{'...' if len(bad) > 10 else ''}")
    return problems


def assert_valid(schematic: SpongeSchematic) -> None:
    problems = validate(schematic)
    if problems:
        raise SchematicError("; ".join(problems))
