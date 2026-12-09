"""Read and write Sponge Schematic v3 (.schem) files.

Format reference: https://github.com/SpongePowered/Schematic-Specification (version 3).
Uses nbtlib for the NBT layer; this module only handles the schematic-specific
varint block data encoding and the compound layout.
"""
from __future__ import annotations

from pathlib import Path

import nbtlib
from nbtlib import tag

from .model import SchematicError, SpongeSchematic

SUPPORTED_VERSION = 3


def _read_varint_array(data: bytes) -> list[int]:
    """Sponge's BlockData is a stream of LEB128 varints, one per block position."""
    values: list[int] = []
    value = 0
    shift = 0
    for byte in data:
        value |= (byte & 0x7F) << shift
        if byte & 0x80:
            shift += 7
        else:
            values.append(value)
            value = 0
            shift = 0
    if shift != 0:
        raise SchematicError("BlockData ends mid-varint (truncated or corrupt file)")
    return values


def _write_varint_array(values: list[int]) -> bytes:
    out = bytearray()
    for value in values:
        if value < 0:
            raise SchematicError(f"cannot encode negative palette index {value}")
        v = value
        while True:
            byte = v & 0x7F
            v >>= 7
            if v:
                out.append(byte | 0x80)
            else:
                out.append(byte)
                break
    return bytes(out)


def read_schem(path: str | Path) -> SpongeSchematic:
    nbt_file = nbtlib.load(path)
    root = nbt_file.root if hasattr(nbt_file, "root") else nbt_file
    # Sponge v3 wraps everything under a "Schematic" compound.
    schematic = root.get("Schematic", root)

    version = int(schematic.get("Version", -1))
    if version != SUPPORTED_VERSION:
        raise SchematicError(f"unsupported schematic version {version}, only v{SUPPORTED_VERSION} is supported")

    width = int(schematic["Width"])
    height = int(schematic["Height"])
    length = int(schematic["Length"])
    offset_tag = schematic.get("Offset")
    offset = tuple(int(v) for v in offset_tag) if offset_tag is not None else (0, 0, 0)

    blocks_compound = schematic["Blocks"]
    palette_compound = blocks_compound["Palette"]
    palette = {str(name): int(idx) for name, idx in palette_compound.items()}

    raw = bytes(blocks_compound["BlockStateData"])
    blocks = _read_varint_array(raw)

    block_entities = []
    for entry in blocks_compound.get("BlockEntities", []):
        block_entities.append(dict(entry))

    return SpongeSchematic(
        width=width,
        height=height,
        length=length,
        palette=palette,
        blocks=blocks,
        data_version=int(schematic.get("DataVersion", 3700)),
        offset=offset,
        block_entities=block_entities,
    )


def write_schem(schematic: SpongeSchematic, path: str | Path) -> None:
    block_data = _write_varint_array(schematic.blocks)

    palette_compound = tag.Compound({name: tag.Int(idx) for name, idx in schematic.palette.items()})

    blocks_compound = tag.Compound(
        {
            "Palette": palette_compound,
            "PaletteMax": tag.Int(len(schematic.palette)),
            "BlockStateData": tag.ByteArray(list(block_data)),
        }
    )

    root_compound = tag.Compound(
        {
            "Version": tag.Int(SUPPORTED_VERSION),
            "DataVersion": tag.Int(schematic.data_version),
            "Width": tag.Short(schematic.width),
            "Height": tag.Short(schematic.height),
            "Length": tag.Short(schematic.length),
            "Offset": tag.IntArray(list(schematic.offset)),
            "Blocks": blocks_compound,
        }
    )

    nbt_file = nbtlib.File({"Schematic": root_compound})
    nbt_file.save(path, gzipped=True)
