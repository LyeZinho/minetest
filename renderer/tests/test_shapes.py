from pathlib import Path

import numpy as np
import pytest

from citymustgrow_preview_renderer import BlockTextureMapper, ResourcePackTextures, expand_shapes, render_isometric

TEXTURE_PACK = Path(__file__).parent.parent.parent / "texturepacks" / "VanillaXBR - 1.21.3.zip"


def _one(block: str) -> np.ndarray:
    grid = np.full((1, 1, 1), "", dtype=object)
    grid[0, 0, 0] = block
    return expand_shapes(grid)


def test_a_full_block_fills_its_eight_half_cells():
    assert (_one("minecraft:stone") != "").sum() == 8


def test_a_stair_fills_six_and_is_high_on_the_side_it_faces():
    east = _one("minecraft:oak_stairs[facing=east]")
    assert (east != "").sum() == 6
    assert (east[0] != "").all()                    # the bottom layer is whole
    assert (east[1, :, 1] != "").all()              # the upper half stands on the east (x+) side
    assert (east[1, :, 0] == "").all()
    south = _one("minecraft:oak_stairs[facing=south]")
    assert (south[1, 1, :] != "").all() and (south[1, 0, :] == "").all()


def test_an_upside_down_stair_hangs_from_its_top():
    stair = _one("minecraft:oak_stairs[facing=west,half=top]")
    assert (stair[1] != "").all()
    assert (stair[0, :, 0] != "").all() and (stair[0, :, 1] == "").all()


def test_slabs_fill_the_layer_they_say():
    assert (_one("minecraft:oak_slab[type=bottom]")[1] == "").all()
    assert (_one("minecraft:oak_slab[type=top]")[0] == "").all()
    assert (_one("minecraft:oak_slab[type=double]") != "").all()


def test_a_torch_is_one_small_cell():
    assert (_one("minecraft:torch") != "").sum() == 1


def test_a_shelf_hangs_on_the_wall_behind_it():
    south = _one("minecraft:oak_shelf[facing=south]")
    assert (south != "").sum() == 4
    assert (south[:, 0, :] != "").all() and (south[:, 1, :] == "").all()    # the north half: the wall it faces away from
    east = _one("minecraft:spruce_shelf[facing=east]")
    assert (east[:, :, 0] != "").all() and (east[:, :, 1] == "").all()


def test_an_open_trapdoor_still_stands_against_the_side_behind_it():
    west = _one("minecraft:oak_trapdoor[facing=west,open=true]")
    assert (west[:, :, 1] != "").all() and (west[:, :, 0] == "").all()


def test_a_hanging_lantern_is_under_the_ceiling_and_a_standing_one_on_the_floor():
    hung = _one("minecraft:lantern[hanging=true]")
    assert (hung != "").sum() == 1 and (hung[1] != "").sum() == 1
    stood = _one("minecraft:lantern[hanging=false]")
    assert (stood != "").sum() == 1 and (stood[0] != "").sum() == 1


@pytest.mark.parametrize("flower", ["poppy", "fern", "dandelion", "allium", "cornflower", "oxeye_daisy", "dead_bush"])
def test_a_potted_flower_is_one_small_cell(flower):
    assert (_one(f"minecraft:potted_{flower}") != "").sum() == 1


@pytest.mark.skipif(not TEXTURE_PACK.exists(), reason="resource pack zip not present")
@pytest.mark.parametrize("block", [
    "minecraft:oak_shelf[facing=south]", "minecraft:spruce_shelf[facing=east]", "minecraft:jungle_shelf[facing=north]",
    "minecraft:potted_poppy", "minecraft:potted_fern", "minecraft:potted_oxeye_daisy", "minecraft:potted_dead_bush",
    "minecraft:lantern[hanging=true]", "minecraft:note_block", "minecraft:spruce_log", "minecraft:oak_door[half=lower]",
])
def test_what_furnishes_a_room_has_a_texture_of_its_own(block):
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    grid = np.full((1, 1, 1), block, dtype=object)
    render_isometric(expand_shapes(grid), mapper, textures, tile_size=16, subdiv=2)
    assert textures.missing_names == set()


@pytest.mark.skipif(not TEXTURE_PACK.exists(), reason="resource pack zip not present")
def test_a_whole_block_drawn_in_half_cells_is_the_block_drawn_whole():
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    grid = np.full((2, 2, 3), "minecraft:cobblestone", dtype=object)
    whole = render_isometric(grid, mapper, textures, tile_size=16)
    fine = render_isometric(expand_shapes(grid), mapper, textures, tile_size=16, subdiv=2)
    assert fine.size == whole.size
    # Not byte for byte: a quarter of a texture warped on its own rounds its edge pixels differently.
    a, b = np.array(whole).astype(int), np.array(fine).astype(int)
    assert (np.abs(a - b).sum(-1) > 0).mean() < 0.1


@pytest.mark.skipif(not TEXTURE_PACK.exists(), reason="resource pack zip not present")
def test_a_stair_is_not_drawn_as_a_cube():
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    cube = np.full((1, 1, 1), "minecraft:oak_planks", dtype=object)
    stair = np.full((1, 1, 1), "minecraft:oak_stairs[facing=west]", dtype=object)
    drawn_cube = render_isometric(expand_shapes(cube), mapper, textures, tile_size=16, subdiv=2)
    drawn_stair = render_isometric(expand_shapes(stair), mapper, textures, tile_size=16, subdiv=2)
    assert drawn_cube.tobytes() != drawn_stair.tobytes()


@pytest.mark.skipif(not TEXTURE_PACK.exists(), reason="resource pack zip not present")
def test_the_far_top_corner_of_a_tall_grid_is_on_the_canvas():
    # A solid 4-high cube: its back column's top face must be drawn, at the very top of the image.
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    background = (54, 57, 63, 255)
    img = render_isometric(np.full((4, 2, 2), "minecraft:cobblestone", dtype=object), mapper, textures, tile_size=16,
                           background=background)
    assert img.height == (2 + 2) * 8 + 4 * 16
    top_rows = np.array(img)[:4]
    assert (top_rows != np.array(background)).any()
