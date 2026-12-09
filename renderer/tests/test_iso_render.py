from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from citymustgrow_preview_renderer import render_isometric, rotate_y, schematic_to_grid
from citymustgrow_preview_renderer.block_mapping import BlockTextureMapper, strip_block_state
from citymustgrow_preview_renderer.texture_atlas import ResourcePackTextures
from sponge_schematic import SpongeSchematic

TEXTURE_PACK = Path(__file__).parent.parent.parent / "texturepacks" / "VanillaXBR - 1.21.3.zip"
pytestmark = pytest.mark.skipif(not TEXTURE_PACK.exists(), reason="resource pack zip not present")


def _box_grid():
    grid = np.full((2, 2, 2), "", dtype=object)
    grid[0, :, :] = "minecraft:stone"
    grid[1, 0, 0] = "minecraft:glass"
    return grid


def test_rotate_y_is_a_4_cycle():
    grid = _box_grid()
    assert np.array_equal(rotate_y(grid, 4), grid)
    assert not np.array_equal(rotate_y(grid, 1), grid)


def test_render_produces_a_nonempty_image():
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    img = render_isometric(_box_grid(), mapper, textures, tile_size=16)
    assert isinstance(img, Image.Image)
    assert img.width > 0 and img.height > 0
    # not just flat background: some pixel differs from the corner (background) colour
    bg = img.getpixel((0, 0))
    assert img.getpixel((img.width // 2, img.height // 2)) != bg


def test_render_has_no_missing_textures_for_mapped_blocks():
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    render_isometric(_box_grid(), mapper, textures, tile_size=16)
    assert textures.missing_names == set()


def test_schematic_to_grid_matches_block_at():
    s = SpongeSchematic(
        width=2, height=1, length=1,
        palette={"minecraft:air": 0, "minecraft:stone": 1},
        blocks=[1, 0],
    )
    grid = schematic_to_grid(s)
    assert grid[0, 0, 0] == "minecraft:stone"
    assert grid[0, 0, 1] == "minecraft:air"


def test_strip_block_state():
    assert strip_block_state("minecraft:oak_stairs[facing=north,half=bottom]") == "minecraft:oak_stairs"
    assert strip_block_state("minecraft:stone") == "minecraft:stone"
