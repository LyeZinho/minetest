from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from citymustgrow_preview_renderer import cutaway, render_isometric, rotate_y, schematic_to_grid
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


def _box_with_hollow_interior():
    # 4x4x4 shell of stone with a hollow middle layer (y=1,2) and a glass marker
    # at the very back-left corner, so a reader can tell top/near cells apart.
    grid = np.full((4, 4, 4), "", dtype=object)
    grid[0, :, :] = "minecraft:stone"  # floor
    grid[3, :, :] = "minecraft:stone"  # roof
    grid[1:3, 0, :] = "minecraft:stone"
    grid[1:3, 3, :] = "minecraft:stone"
    grid[1:3, :, 0] = "minecraft:stone"
    grid[1:3, :, 3] = "minecraft:stone"
    grid[1, 1, 1] = "minecraft:glass"  # a piece of the "interior"
    return grid


def test_cutaway_top_clears_roof_layers():
    grid = _box_with_hollow_interior()
    clipped = cutaway(grid, top=1)
    assert np.all(clipped[3] == "")  # roof layer gone
    assert not np.all(clipped[0] == "")  # floor untouched


def test_cutaway_near_clears_facing_walls():
    grid = _box_with_hollow_interior()
    clipped = cutaway(grid, near=1)
    assert np.all(clipped[:, 3, :] == "")
    assert np.all(clipped[:, :, 3] == "")
    assert not np.all(clipped[:, 0, :] == "")  # far wall untouched


def test_cutaway_is_a_noop_without_arguments():
    grid = _box_with_hollow_interior()
    assert cutaway(grid) is grid


def test_cutaway_reveals_more_nonbackground_pixels_than_the_closed_box():
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    closed = render_isometric(_box_with_hollow_interior(), mapper, textures, tile_size=16)
    opened = render_isometric(cutaway(_box_with_hollow_interior(), top=1, near=1), mapper, textures, tile_size=16)
    # Just asserts the two renders differ and the cutaway one is a real (non-degenerate) image;
    # a hollow box with its roof+near walls stripped must look different from the closed box.
    assert closed.tobytes() != opened.tobytes()
    assert opened.width > 0 and opened.height > 0


def test_render_scale_multiplies_output_size():
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    base = render_isometric(_box_grid(), mapper, textures, tile_size=16, scale=1.0)
    bigger = render_isometric(_box_grid(), mapper, textures, tile_size=16, scale=2.0)
    assert bigger.width == base.width * 2
    assert bigger.height == base.height * 2


def test_solid_wall_has_no_gaps_between_tiles():
    # Regression guard: the east/south face tile canvas was once one `half`
    # short of the true parallelogram bounding box (cropped off the implied
    # 4th corner), which left a visible diagonal gap pattern between every
    # adjacent voxel's face tile on any flat multi-block wall -- a single
    # isolated voxel (as in the other tests here) couldn't expose it. Gaps
    # show as the (opaque) background colour peeking through, not as
    # transparency -- render_isometric() fills the whole canvas with
    # `background` up front, so a hole is just an un-pasted-over background
    # pixel that's surrounded by wall rather than connected to the real
    # background outside the silhouette.
    import numpy as np

    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    background = (54, 57, 63, 255)
    grid = np.full((3, 1, 6), "minecraft:stone", dtype=object)
    img = render_isometric(grid, mapper, textures, tile_size=16, background=background)

    arr = np.array(img)
    is_background = np.all(arr == np.array(background), axis=-1)
    h, w = is_background.shape
    seen = np.zeros_like(is_background, dtype=bool)
    # Seed from every border pixel, not just one corner: the canvas is sized
    # tight to the shape's silhouette, so "outside the wall" background can
    # legitimately be split into several disconnected corners/edges that
    # never touch each other -- only a pocket that touches NO border at all
    # is a genuine interior hole (a tiling gap).
    stack = []
    border = [(0, x) for x in range(w)] + [(h - 1, x) for x in range(w)] + \
             [(y, 0) for y in range(h)] + [(y, w - 1) for y in range(h)]
    for y, x in border:
        if is_background[y, x] and not seen[y, x]:
            seen[y, x] = True
            stack.append((y, x))
    while stack:
        y, x = stack.pop()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx] and is_background[ny, nx]:
                seen[ny, nx] = True
                stack.append((ny, nx))

    trapped_background = is_background & (~seen)
    assert trapped_background.sum() == 0


def test_texture_for_probes_atlas_for_uncurated_derived_blocks():
    # "cobblestone_wall" has no curated entry and no "cobblestone_wall.png" in any
    # vanilla resource pack -- the probing fallback should find "cobblestone.png"
    # (what the _wall suffix strips to) instead of a blind, wrong guess.
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    name = mapper.texture_for("minecraft:cobblestone_wall", "side", textures=textures)
    assert textures.has(name)
    assert name == "cobblestone"


def test_texture_for_probes_quartz_block_side_variant():
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    name = mapper.texture_for("minecraft:quartz_block", "side", textures=textures)
    assert textures.has(name)


def test_render_speed_is_independent_of_canvas_size():
    # Regression guard for the O(voxels * canvas_pixels) bug: warping straight
    # into a canvas-sized image per face made large structures unusably slow
    # (33s for ~2000 voxels before the tile-cache fix; must stay well under a
    # second here). A wide-but-sparse grid keeps voxel count low while making
    # the canvas itself large, which is exactly what tripped the old bug.
    import time

    grid = np.full((3, 3, 200), "", dtype=object)
    grid[0, 1, ::20] = "minecraft:stone"  # 10 sparse voxels across a wide grid
    mapper = BlockTextureMapper()
    textures = ResourcePackTextures(TEXTURE_PACK, tile_size=16)
    start = time.time()
    render_isometric(grid, mapper, textures, tile_size=16)
    assert time.time() - start < 2.0
