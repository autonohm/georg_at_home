import pytest

from sim_worlds import world_files


def test_missing_files_lists_a_named_splat_that_is_not_there(tmp_path):
    there = tmp_path / "splat.ply"
    there.write_bytes(b"")
    assert world_files.missing_files({"camera_splat": str(there)}) == []
    gone = str(tmp_path / "gone.ply")
    assert world_files.missing_files({"camera_splat": gone}) == [gone]


def test_a_world_without_named_files_is_complete():
    assert world_files.missing_files({"objects": {}}) == []


def test_check_stops_with_the_missing_files_and_the_world_name(tmp_path):
    world = tmp_path / "Room.yaml"
    world.write_text(f"camera_splat: {tmp_path / 'gone.ply'}\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=r"Room\.yaml.*gone\.ply"):
        world_files.check(world)


def test_missing_files_lists_a_named_physics_world_that_is_not_there(tmp_path):
    gone = str(tmp_path / "physics.xml")
    assert world_files.missing_files({"physics_mjcf": gone}) == [gone]
