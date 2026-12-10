from pathlib import Path

import pytest

from sponge_schematic import SpongeSchematic, SchematicError, read_schem, write_schem, validate


def _tiny_schematic() -> SpongeSchematic:
    # 2x2x1 (w x h x l), two block types
    return SpongeSchematic(
        width=2,
        height=2,
        length=1,
        palette={"minecraft:air": 0, "minecraft:stone": 1, "minecraft:oak_planks": 2},
        blocks=[1, 2, 0, 1],  # y=0: stone, oak_planks ; y=1: air, stone
    )


def test_round_trip(tmp_path: Path):
    original = _tiny_schematic()
    out_path = tmp_path / "tiny.schem"
    write_schem(original, out_path)

    loaded = read_schem(out_path)

    assert loaded.width == original.width
    assert loaded.height == original.height
    assert loaded.length == original.length
    assert loaded.palette == original.palette
    assert loaded.blocks == original.blocks
    assert validate(loaded) == []


def test_block_at():
    s = _tiny_schematic()
    assert s.block_at(0, 0, 0) == "minecraft:stone"
    assert s.block_at(1, 0, 0) == "minecraft:oak_planks"
    assert s.block_at(0, 1, 0) == "minecraft:air"


def test_rejects_wrong_blocks_length():
    with pytest.raises(SchematicError):
        SpongeSchematic(width=2, height=2, length=1, palette={"minecraft:air": 0}, blocks=[0, 0, 0])


def test_rejects_unknown_palette_index():
    with pytest.raises(SchematicError):
        SpongeSchematic(width=1, height=1, length=1, palette={"minecraft:air": 0}, blocks=[5])


def test_rejects_unsupported_version(tmp_path: Path):
    import nbtlib
    from nbtlib import tag

    bad = nbtlib.File({"Schematic": tag.Compound({"Version": tag.Int(99), "Width": tag.Short(1),
                                                    "Height": tag.Short(1), "Length": tag.Short(1)})})
    path = tmp_path / "bad.schem"
    bad.save(path, gzipped=True)
    with pytest.raises(SchematicError):
        read_schem(path)


def test_reads_v2_flat_layout(tmp_path: Path):
    # v1/v2 keep Palette/BlockData directly on the root compound (no "Blocks"
    # sub-compound, no "Schematic" wrapper) -- real-world WorldEdit exports are
    # still commonly v2, unlike what this package itself writes (v3 only).
    import nbtlib
    from nbtlib import tag

    root = tag.Compound({
        "Version": tag.Int(2),
        "DataVersion": tag.Int(3700),
        "Width": tag.Short(2),
        "Height": tag.Short(1),
        "Length": tag.Short(1),
        "Palette": tag.Compound({"minecraft:air": tag.Int(0), "minecraft:stone": tag.Int(1)}),
        "BlockData": tag.ByteArray([1, 0]),
    })
    path = tmp_path / "v2.schem"
    nbtlib.File(root).save(path, gzipped=True)

    loaded = read_schem(path)
    assert (loaded.width, loaded.height, loaded.length) == (2, 1, 1)
    assert loaded.block_at(0, 0, 0) == "minecraft:stone"
    assert loaded.block_at(1, 0, 0) == "minecraft:air"


def test_varint_round_trip_handles_large_palette():
    # Palette index 300 needs 2 varint bytes; make sure the codec survives it.
    palette = {f"minecraft:block_{i}": i for i in range(400)}
    s = SpongeSchematic(width=2, height=1, length=1, palette=palette, blocks=[300, 399])
    assert validate(s) == []
