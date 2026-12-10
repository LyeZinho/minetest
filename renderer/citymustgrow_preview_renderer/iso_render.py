"""Textured isometric (2:1 dimetric) renderer for a voxel grid.

Fixed camera, no perspective / real 3D engine: only three cube faces are ever
visible (top, east, south), each is a texture warped into the matching
rhombus/parallelogram with a plain affine transform, painted back-to-front.
To look at a structure "from another angle", rotate the grid 90 degrees
around Y before rendering (`rotate_y`) instead of moving a camera.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from .block_mapping import BlockTextureMapper
from .texture_atlas import ResourcePackTextures

# Shading applied per face so the cube silhouette reads even with flat textures.
_FACE_SHADE = {"top": 1.0, "east": 0.75, "south": 0.6}


def rotate_y(grid: np.ndarray, times: int) -> np.ndarray:
    """Rotates a (height, length, width) grid of block-id strings by 90*times
    degrees around the vertical (y) axis. Keeps the renderer's single fixed
    camera but lets the caller look at any of the 4 horizontal angles."""
    times = times % 4
    out = grid
    for _ in range(times):
        # swap length/width axes and flip one, i.e. rotate each horizontal (z,x) slice
        out = np.flip(np.swapaxes(out, 1, 2), axis=2)
    return out


def cutaway(grid: np.ndarray, top: int = 0, near: int = 0) -> np.ndarray:
    """Dollhouse-style interior view: clears (sets to air) the top `top` Y-layers
    (removes the roof) and the nearest `near` rows of X and Z (removes the two
    walls facing the camera), on a COPY of the grid. Apply after `rotate_y`
    (so "near" always means "facing the current camera angle"). `top`/`near`
    of 0 is a no-op (same grid returned, not copied)."""
    if top <= 0 and near <= 0:
        return grid
    height, length, width = grid.shape
    out = grid.copy()
    if top > 0:
        out[max(height - top, 0):, :, :] = ""
    if near > 0:
        out[:, max(length - near, 0):, :] = ""
        out[:, :, max(width - near, 0):] = ""
    return out


def _shade(img: Image.Image, factor: float) -> Image.Image:
    if factor == 1.0:
        return img
    arr = np.array(img).astype(np.float32)
    arr[..., :3] *= factor
    np.clip(arr, 0, 255, out=arr)
    return Image.fromarray(arr.astype("uint8"), "RGBA")


def _affine_from_triangle(src_pts, dst_pts):
    """Returns the 6 PIL AFFINE coefficients mapping dst-space back to src-space,
    given 3 (src -> dst) point correspondences that define a parallelogram
    (the 4th corner is implied: p3 = p1 + p2 - p0)."""
    (sx0, sy0), (sx1, sy1), (sx2, sy2) = src_pts
    (dx0, dy0), (dx1, dy1), (dx2, dy2) = dst_pts

    # Forward: dst = A @ (src - src0) + dst0
    src_mat = np.array([[sx1 - sx0, sx2 - sx0], [sy1 - sy0, sy2 - sy0]], dtype=float)
    dst_mat = np.array([[dx1 - dx0, dx2 - dx0], [dy1 - dy0, dy2 - dy0]], dtype=float)
    A = dst_mat @ np.linalg.inv(src_mat)
    t = np.array([dx0, dy0]) - A @ np.array([sx0, sy0])

    A_inv = np.linalg.inv(A)
    t_inv = -A_inv @ t
    a, b = A_inv[0]
    d, e = A_inv[1]
    return (a, b, t_inv[0], d, e, t_inv[1])


def _face_specs(s: int) -> dict:
    """Per-face geometry in LOCAL coordinates (independent of any voxel's
    position): a small canvas size, the 3 destination points a texture square
    warps to inside it, and the offset to paste that small canvas at relative
    to a voxel's screen anchor. Precomputing this once (vs. per voxel, in
    absolute canvas coordinates) is what makes rendering large structures
    fast: each face is warped into a tile-sized image, not a canvas-sized one.

    east/south are PARALLELOGRAMS, not rectangles: their implied 4th corner
    (p1 + p2 - p0) sits a further `half` below the two named points reach, so
    the canvas must be `s + half` tall, not `s` -- using just `s` silently
    cropped off that bottom sliver, which is exactly the overlap neighbouring
    voxels need to tile without a gap (caused a visible diagonal-cut/gap
    pattern across any flat wall of repeated blocks)."""
    half = s // 2
    return {
        "top": {"size": (2 * s, s), "dst": [(s, 0), (2 * s, half), (0, half)],
                "offset": (-s, 0)},
        "east": {"size": (s, s + half), "dst": [(s, 0), (0, half), (s, s)],
                 "offset": (0, half)},
        "south": {"size": (s, s + half), "dst": [(0, 0), (s, half), (0, s)],
                  "offset": (-s, half)},
    }


def _warp_face(texture: Image.Image, dst_pts, canvas_size) -> Image.Image:
    s = texture.size[0]
    src_pts = [(0, 0), (s, 0), (0, s)]
    coeffs = _affine_from_triangle(src_pts, dst_pts)
    return texture.transform(canvas_size, Image.AFFINE, coeffs, resample=Image.NEAREST)


def render_isometric(
    grid: np.ndarray,
    mapper: BlockTextureMapper,
    textures: ResourcePackTextures,
    tile_size: int = 32,
    background=(54, 57, 63, 255),
    scale: float = 1.0,
    subdiv: int = 1,
) -> Image.Image:
    """`grid` is a numpy array of dtype object, shape (height, length, width), each
    cell a block id string (or None/"" for air).

    `subdiv=2` says the grid is at half-block resolution (see `shapes.expand_shapes`):
    each cell is drawn half a tile wide with the quarter of the block's texture
    that falls on it, so a whole block still shows its whole texture once."""
    if subdiv not in (1, 2):
        raise ValueError(f"subdiv must be 1 or 2, got {subdiv}")
    height, length, width = grid.shape
    s = tile_size // subdiv
    specs = _face_specs(s)
    tile_cache: dict[tuple, Image.Image] = {}

    def warped_tile(face: str, block_id: str, y: int, z: int, x: int) -> Image.Image:
        texture_name = mapper.texture_for(block_id, "top" if face == "top" else "side", textures=textures)
        if subdiv == 1:
            quarter = (0, 0)
        elif face == "top":
            quarter = (x % 2, z % 2)
        else:
            quarter = ((z if face == "east" else x) % 2, 1 - y % 2)
        key = (face, texture_name, quarter)
        cached = tile_cache.get(key)
        if cached is None:
            spec = specs[face]
            tex = textures.get(texture_name)
            if subdiv == 2:
                u, v = quarter[0] * s, quarter[1] * s
                tex = tex.crop((u, v, u + s, v + s))
            cached = _shade(_warp_face(tex, spec["dst"], spec["size"]), _FACE_SHADE[face])
            tile_cache[key] = cached
        return cached

    canvas_w = (width + length) * s
    canvas_h = (width + length) * (s // 2) + height * s
    canvas = Image.new("RGBA", (canvas_w, canvas_h), background)
    origin_x = length * s  # keeps everything in positive screen coordinates

    def anchor(x: int, y: int, z: int) -> tuple[int, int]:
        sx = origin_x + (x - z) * s
        # The top layer's far corner sits on the canvas's top edge: measured down from there, so a
        # tall grid's upper back corner is never cut off (it was, when this counted up from y=1).
        sy = (x + z) * (s // 2) + (height - 1 - y) * s
        return sx, sy

    def empty(y: int, z: int, x: int) -> bool:
        if not (0 <= y < height and 0 <= z < length and 0 <= x < width):
            return True
        cell = grid[y, z, x]
        return not cell or mapper.is_invisible(cell)

    voxels = [
        (y, z, x)
        for y in range(height)
        for z in range(length)
        for x in range(width)
        if not empty(y, z, x)
    ]
    voxels.sort(key=lambda p: (p[0], p[2] + p[1], p[2]))  # y, then x+z, then x: proven iso draw order

    for y, z, x in voxels:
        block_id = grid[y, z, x]
        ax, ay = anchor(x, y, z)

        if empty(y + 1, z, x):
            tile = warped_tile("top", block_id, y, z, x)
            ox, oy = specs["top"]["offset"]
            canvas.paste(tile, (ax + ox, ay + oy), tile)

        if empty(y, z, x + 1):
            tile = warped_tile("east", block_id, y, z, x)
            ox, oy = specs["east"]["offset"]
            canvas.paste(tile, (ax + ox, ay + oy), tile)

        if empty(y, z + 1, x):
            tile = warped_tile("south", block_id, y, z, x)
            ox, oy = specs["south"]["offset"]
            canvas.paste(tile, (ax + ox, ay + oy), tile)

    result = canvas.crop(canvas.getbbox() or (0, 0, canvas_w, canvas_h))
    if scale != 1.0:
        result = result.resize((max(1, round(result.width * scale)), max(1, round(result.height * scale))),
                                Image.NEAREST)
    return result
