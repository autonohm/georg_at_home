import yaml

from georg_sim.map_yaml import dump_map


def test_dump_map_writes_each_point_list_on_one_line():
    doc = {
        "map": {"resolution": 0.05, "origin": [-0.3, -0.3]},
        "polygons": [{"name": "Hindernis_0", "points": [[0.0, 0.0], [1.5, 0.0], [1.5, 2.0]]}],
    }
    text = dump_map(doc)
    assert "  origin: [-0.3, -0.3]\n" in text
    assert "  points: [[0.0, 0.0], [1.5, 0.0], [1.5, 2.0]]\n" in text
    assert yaml.safe_load(text) == doc


def test_dump_map_keeps_key_order_and_mappings_in_block_style():
    doc = {"objects": {"Start": {"type": "sim_start", "position": [1.0, 2.0]}}, "camera_scene": "x"}
    assert dump_map(doc) == (
        "objects:\n  Start:\n    type: sim_start\n    position: [1.0, 2.0]\ncamera_scene: x\n"
    )


def test_dump_map_does_not_wrap_long_point_lists():
    points = [[float(i), float(i)] for i in range(100)]
    text = dump_map({"points": points})
    assert len(text.splitlines()) == 1
    assert yaml.safe_load(text) == {"points": points}
