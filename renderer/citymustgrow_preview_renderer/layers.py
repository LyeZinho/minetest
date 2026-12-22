"""Layered views of a generated structure: the same building with its roof off, its walls off,
opened like a doll's house, storey by storey, or only what stands inside.

A view is a mask of cells to hide, worked out from what each cell is FOR (the generator's role of
it) and from which cells are indoors, never from the block it became: a roof of planks and a floor
of planks are told apart. All arrays are (height, length, width), i.e. [y, z, x], like the grids
the renderer draws, and are not rotated: `turns` says which way the camera will look.
"""
from __future__ import annotations

import numpy as np

from .iso_render import rotate_y

#: What covers the building.
ROOF = frozenset({"ROOF", "RIDGE", "GABLE", "AWNING", "SHINGLE", "CANOPY", "STRIPE"})
#: What one walks on inside, and the stairs between storeys.
FLOOR = frozenset({"FLOOR", "STEP", "HATCH"})
#: The land and what grows or lies on it: never hidden.
GROUND = frozenset({"GROUND", "TRACK", "PAVING", "FARMLAND", "WATER", "CROP", "BUSH", "DECK"})
#: What stands in a room besides the furniture proper (the dump names the furniture roles itself):
#: what lights it, what lies on its floor or hangs in it, and the boards and doors a storey is
#: divided with (a room's own, not the building's walls: they stay when the walls come off).
FITTINGS = frozenset({"LIGHT", "LANTERN", "HAY", "CHAIN", "LUMBER", "TARGET", "CARPET", "CARPET_B", "CARPET_C", "HOOD",
                      "LAMP", "POT", "PARTITION", "INNER_DOOR_LOWER", "INNER_DOOR_UPPER"})
#: Nothing there.
EMPTY = frozenset({"", "OUTSIDE", "CLEAR"})

VIEWS = ("exterior", "no_roof", "no_walls", "open", "interior")


def groups(roles: np.ndarray, indoors: np.ndarray, furniture: frozenset[str] = frozenset()) -> np.ndarray:
    """Each cell's layer: 'roof', 'wall', 'floor', 'inside', 'ground' or ''.

    Whatever is built above the highest room is roof too: a tower's stone cap or a hall's flat
    deck has no roof role of its own.
    """
    out = np.full(roles.shape, "", dtype=object)
    inside = frozenset(furniture) | FITTINGS
    ceiling = int(np.nonzero(indoors.any(axis=(1, 2)))[0].max()) if indoors.any() else roles.shape[0]
    for index, role in np.ndenumerate(roles):
        if role in EMPTY:
            continue
        if role in GROUND:
            out[index] = "ground"
        elif role in ROOF or index[0] > ceiling:
            out[index] = "roof"
        elif role in FLOOR:
            out[index] = "floor"
        elif role in inside:
            out[index] = "inside"
        else:
            out[index] = "wall"
    return out


def storeys(roles: np.ndarray) -> list[int]:
    """The y of each storey's floor, bottom up: the layers that are mostly floor."""
    counts = (roles == "FLOOR").sum(axis=(1, 2))
    if counts.max(initial=0) == 0:
        return []
    return [int(y) for y in np.nonzero(counts >= 0.4 * counts.max())[0]]


def near_columns(indoors: np.ndarray, turns: int = 0) -> np.ndarray:
    """The (z, x) columns between the camera and the rooms, for a camera that looks at the grid
    turned `turns` quarter turns: the two walls towards it and whatever stands before them (a
    porch's posts, a ledge). A wall with rooms on both sides (a partition) is not one of them: it
    shows how the inside is divided."""
    plan = rotate_y(indoors, turns).any(axis=0)
    # After the turn the camera sees the faces towards +x and +z: a near column has a room somewhere
    # behind it (smaller z and x) and none ahead of it (greater z and x).
    accumulate = np.logical_or.accumulate
    behind = accumulate(accumulate(plan, axis=0), axis=1)
    ahead = accumulate(accumulate(plan[::-1, ::-1], axis=0), axis=1)[::-1, ::-1]
    near = behind & ~ahead
    column = np.broadcast_to(near, (indoors.shape[0],) + near.shape)
    return rotate_y(column, (4 - turns) % 4).any(axis=0)


def hidden(roles: np.ndarray, indoors: np.ndarray, view: str, turns: int = 0,
           furniture: frozenset[str] = frozenset(), storey: int | None = None) -> np.ndarray:
    """The cells `view` leaves out.

    - ``exterior``: nothing (the building as one sees it from outside);
    - ``no_roof``: the roof off, every wall standing;
    - ``no_walls``: the walls off, the roof and what is inside left;
    - ``open``: the roof off and the two walls towards the camera, a doll's house;
    - ``interior``: only the floors and what stands on them;
    - ``storey`` (with `storey` = 0, 1, ...): that storey seen from above, all that is over it
      taken off, and the two walls towards the camera.
    """
    layer = groups(roles, indoors, furniture)
    if view == "exterior":
        return np.zeros(roles.shape, dtype=bool)
    if view == "no_roof":
        return layer == "roof"
    if view == "no_walls":
        return layer == "wall"
    if view == "interior":
        return (layer == "roof") | (layer == "wall")
    near = (layer == "wall") & near_columns(indoors, turns)[None, :, :]
    if view == "open":
        return (layer == "roof") | near
    if view == "storey":
        floors = storeys(roles)
        if storey is None or not 0 <= storey < len(floors):
            raise ValueError(f"storey must be one of 0..{len(floors) - 1}, got {storey!r}")
        out = (layer == "roof") | near
        if storey + 1 < len(floors):
            out[floors[storey + 1]:, :, :] = True
            out &= layer != "ground"
        return out
    raise ValueError(f"view must be one of {VIEWS + ('storey',)}, got {view!r}")


def without(grid: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """A copy of `grid` with the masked cells empty."""
    out = grid.copy()
    out[mask] = ""
    return out
