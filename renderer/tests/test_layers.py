import numpy as np
import pytest

from citymustgrow_preview_renderer import layers


def house(storeys=1):
    """A 5x5 box per storey: floor, two wall layers, then a roof layer; a bed inside."""
    height = 3 * storeys + 1
    roles = np.full((height, 7, 7), "OUTSIDE", dtype=object)
    indoors = np.zeros(roles.shape, dtype=bool)
    roles[0] = "GROUND"
    for s in range(storeys):
        y = 3 * s
        roles[y, 1:6, 1:6] = "FLOOR"
        for wall in (y + 1, y + 2):
            roles[wall, 1:6, 1:6] = "WALL"
            roles[wall, 2:5, 2:5] = "CLEAR"
            indoors[wall, 2:5, 2:5] = True
    roles[1, 3, 3] = "BED_HEAD"
    roles[height - 1, 1:6, 1:6] = "ROOF"
    return roles, indoors


FURNITURE = frozenset({"BED_HEAD"})


def test_groups_tell_roof_wall_floor_inside_and_ground():
    roles, indoors = house()
    layer = layers.groups(roles, indoors, FURNITURE)
    assert layer[3, 3, 3] == "roof"
    assert layer[1, 1, 3] == "wall"
    assert layer[0, 3, 3] == "floor"
    assert layer[1, 3, 3] == "inside"
    assert layer[0, 0, 0] == "ground"
    assert layer[1, 2, 2] == ""


def test_what_is_built_over_the_highest_room_is_roof_whatever_its_role():
    roles, indoors = house()
    roles[3, 1:6, 1:6] = "MASONRY"
    assert (layers.groups(roles, indoors)[3, 1:6, 1:6] == "roof").all()


def test_no_roof_takes_only_the_roof_and_no_walls_only_the_walls():
    roles, indoors = house()
    layer = layers.groups(roles, indoors, FURNITURE)
    assert (layers.hidden(roles, indoors, "no_roof", furniture=FURNITURE) == (layer == "roof")).all()
    assert (layers.hidden(roles, indoors, "no_walls", furniture=FURNITURE) == (layer == "wall")).all()
    assert not layers.hidden(roles, indoors, "exterior").any()


def test_interior_leaves_the_floor_the_furniture_and_the_land():
    roles, indoors = house()
    shown = ~layers.hidden(roles, indoors, "interior", furniture=FURNITURE)
    kept = set(roles[shown & (roles != "OUTSIDE") & (roles != "CLEAR")])
    assert kept == {"GROUND", "FLOOR", "BED_HEAD"}


@pytest.mark.parametrize("turns", [0, 1, 2, 3])
def test_open_takes_the_two_walls_towards_the_camera_and_keeps_the_other_two(turns):
    roles, indoors = house()
    mask = layers.hidden(roles, indoors, "open", turns)
    # the camera sees the +x and +z sides of the turned grid
    turned = layers.rotate_y(mask, turns)
    assert turned[1, 5, 2:5].all() and turned[1, 2:5, 5].all() and turned[1, 5, 5]
    assert not turned[1, 1, 1:5].any() and not turned[1, 1:5, 1].any()
    assert turned[3].sum() == 25


def test_a_partition_between_two_rooms_stays_in_the_open_view():
    roles, indoors = house()
    roles[1:3, 2:5, 3] = "WALL"
    indoors[1:3, 2:5, 3] = False
    mask = layers.hidden(roles, indoors, "open")
    assert not mask[1, 2:5, 3].any()


@pytest.mark.parametrize("role", ["CARPET", "CARPET_B", "CARPET_C", "HOOD", "LAMP", "POT",
                                  "PARTITION", "INNER_DOOR_LOWER", "INNER_DOOR_UPPER"])
def test_what_furnishes_or_divides_a_room_stays_when_the_walls_come_off(role):
    roles, indoors = house()
    roles[1, 3, 3] = role
    assert layers.groups(roles, indoors)[1, 3, 3] == "inside"
    for view in ("no_walls", "interior", "open"):
        assert not layers.hidden(roles, indoors, view)[1, 3, 3]


def test_a_porch_post_before_the_near_wall_goes_with_it():
    roles, indoors = house()
    roles[1, 6, 3] = "POST"
    assert layers.hidden(roles, indoors, "open")[1, 6, 3]


def test_storeys_are_found_and_each_is_shown_without_what_is_over_it():
    roles, indoors = house(storeys=2)
    assert layers.storeys(roles) == [0, 3]
    ground = layers.hidden(roles, indoors, "storey", storey=0)
    assert ground[3:, 1:6, 1:6].all()
    assert not ground[0].any() and not ground[1, 1, 1:5].any()
    top = layers.hidden(roles, indoors, "storey", storey=1)
    assert not top[3, 1:6, 1:6].any() and top[6, 1:6, 1:6].all()
    with pytest.raises(ValueError):
        layers.hidden(roles, indoors, "storey", storey=2)


def test_without_empties_the_masked_cells_of_a_copy():
    grid = np.full((1, 2, 2), "minecraft:stone", dtype=object)
    mask = np.zeros(grid.shape, dtype=bool)
    mask[0, 0, 0] = True
    out = layers.without(grid, mask)
    assert out[0, 0, 0] == "" and grid[0, 0, 0] == "minecraft:stone" and out[0, 1, 1] == "minecraft:stone"
