import os

from georg_sim import worlds

MAPS = os.path.join(os.path.dirname(__file__), "..", "..", "..", "pkg_slam", "maps")


def test_worlds_are_the_map_yamls_with_polygons():
    names = worlds.list_worlds(MAPS)
    assert "Nav_Test.yaml" in names and "Wohnung.yaml" in names
    assert all(n.endswith(".yaml") for n in names)


def test_resolve_accepts_names_and_rejects_unknown_worlds():
    assert worlds.resolve("Wohnung", MAPS).endswith("/Wohnung.yaml")
    assert worlds.resolve("/elsewhere/Wohnung.yaml", MAPS).endswith("/Wohnung.yaml")
    assert worlds.resolve("Nope.yaml", MAPS) is None
    assert worlds.resolve("", MAPS) is None


def test_visuals_next_to_the_map():
    assert worlds.visuals_for(os.path.join(MAPS, "Wohnung.yaml")).endswith("Wohnung_visuals.xml")
    assert worlds.visuals_for(os.path.join(MAPS, "Nav_Test.yaml")) == ""


def test_camera_scene_named_in_the_world_file(tmp_path):
    scene = tmp_path / "house_s1.xml"
    scene.write_text("<mujoco/>", encoding="utf-8")
    world = tmp_path / "House.yaml"
    world.write_text(f"camera_scene: {scene}\npolygons: []\n", encoding="utf-8")
    assert worlds.visuals_for(str(world)) == str(scene)
    world.write_text("camera_scene: /missing/house.xml\npolygons: []\n", encoding="utf-8")
    assert worlds.visuals_for(str(world)) == ""


def test_splat_named_in_the_map_yaml(tmp_path):
    splat = tmp_path / "room.ply"
    splat.write_bytes(b"ply")
    world = tmp_path / "Room.yaml"
    world.write_text(f"camera_splat: {splat}\npolygons: []\n", encoding="utf-8")
    missing = tmp_path / "Gone.yaml"
    missing.write_text("camera_splat: /nowhere/gone.ply\npolygons: []\n", encoding="utf-8")
    assert worlds.splat_for(str(world)) == str(splat)
    assert worlds.splat_for(str(missing)) == ""
    assert worlds.splat_for(os.path.join(MAPS, "Wohnung.yaml")) == ""


def test_splat_floor_height_from_the_map_yaml(tmp_path):
    world = tmp_path / "Library.yaml"
    world.write_text("camera_splat_floor_z: -0.35\npolygons: []\n", encoding="utf-8")
    assert worlds.splat_floor_for(str(world)) == -0.35
    assert worlds.splat_floor_for(os.path.join(MAPS, "Wohnung.yaml")) == 0.0
