from pathlib import Path

from task_manager import core_missions


def test_catalog_reads_changes_without_restart(tmp_path: Path) -> None:
    assert core_missions.xml_missions(tmp_path) == ({}, {})
    file = tmp_path / "demo.xml"
    file.write_text('<root BTCPP_format="4"><BehaviorTree ID="demo"><Wait/></BehaviorTree></root>')
    assert core_missions.xml_missions(tmp_path) == ({"demo": file}, {})
    file.unlink()
    assert core_missions.xml_missions(tmp_path) == ({}, {})


def test_catalog_skips_invalid_xml_and_bad_ids(tmp_path: Path) -> None:
    wrong_id = tmp_path / "greeting.xml"
    wrong_id.write_text('<root BTCPP_format="4"><BehaviorTree ID="other"/></root>')
    invalid = tmp_path / "invalid.xml"
    invalid.write_text("<root>")
    upper = tmp_path / "Upper.xml"
    upper.write_text('<root BTCPP_format="4"><BehaviorTree ID="Upper"/></root>')
    catalog, errors = core_missions.xml_missions(tmp_path)
    assert not catalog
    assert errors.keys() == {"greeting", "invalid", "Upper"}


def test_the_shipped_missions_are_all_valid() -> None:
    shipped = Path(__file__).parents[1] / "config" / "missions"
    catalog, errors = core_missions.xml_missions(shipped)
    assert not errors
    assert {"greeting", "nav2_test", "safety_test", "parallel_demo"} <= catalog.keys()
