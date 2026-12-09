from pathlib import Path

import pytest

from sponge_schematic import SpongeSchematic, write_schem
from citymustgrow_preview_server.core import PreviewSession

TEXTURE_PACK = Path(__file__).parent.parent.parent / "texturepacks" / "VanillaXBR - 1.21.3.zip"
pytestmark = pytest.mark.skipif(not TEXTURE_PACK.exists(), reason="resource pack zip not present")


@pytest.fixture
def schem_file(tmp_path: Path) -> Path:
    s = SpongeSchematic(
        width=2, height=2, length=2,
        palette={"minecraft:air": 0, "minecraft:stone": 1, "minecraft:glass": 2},
        blocks=[1, 1, 1, 1, 2, 0, 0, 0],
    )
    path = tmp_path / "box.schem"
    write_schem(s, path)
    return path


@pytest.fixture
def session() -> PreviewSession:
    return PreviewSession(TEXTURE_PACK, tile_size=16)


def test_validate_schematic_reports_dimensions(session, schem_file):
    result = session.validate_schematic(str(schem_file))
    assert result["valid"] is True
    assert (result["width"], result["height"], result["length"]) == (2, 2, 2)


def test_validate_schematic_missing_file_is_reported_not_raised(session):
    result = session.validate_schematic("/nonexistent/path.schem")
    assert result["valid"] is False
    assert result["errors"]


def test_load_then_render_round_trip(session, schem_file, tmp_path):
    loaded = session.load_schematic(str(schem_file))
    assert loaded["width"] == 2
    out_path = tmp_path / "out.png"
    rendered = session.render(loaded["session_id"], "n", str(out_path))
    assert out_path.exists()
    assert rendered["width"] > 0 and rendered["height"] > 0


def test_render_unknown_session_raises(session):
    with pytest.raises(KeyError):
        session.render("nope", "n", "/tmp/x.png")


def test_render_invalid_angle_raises(session, schem_file, tmp_path):
    loaded = session.load_schematic(str(schem_file))
    with pytest.raises(ValueError):
        session.render(loaded["session_id"], "up", str(tmp_path / "x.png"))


def test_forget_schematic(session, schem_file):
    loaded = session.load_schematic(str(schem_file))
    assert session.forget(loaded["session_id"]) is True
    assert session.forget(loaded["session_id"]) is False
