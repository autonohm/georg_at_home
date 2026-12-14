from pathlib import Path

from task_manager import core_missions


def test_catalog_reads_changes_without_restart(tmp_path: Path) -> None:
    assert core_missions.xml_missions(tmp_path, {}) == ({}, {})
    file = tmp_path / "demo.xml"
    file.write_text('<root BTCPP_format="4"><BehaviorTree ID="demo"><Wait/></BehaviorTree></root>')
    assert core_missions.xml_missions(tmp_path, {}) == ({"demo": file}, {})
    file.unlink()
    assert core_missions.xml_missions(tmp_path, {}) == ({}, {})


def test_catalog_skips_invalid_xml_and_python_collision(tmp_path: Path) -> None:
    conflict = tmp_path / "greeting.xml"
    conflict.write_text('<root BTCPP_format="4"><BehaviorTree ID="greeting"/></root>')
    invalid = tmp_path / "invalid.xml"
    invalid.write_text("<root>")
    catalog, errors = core_missions.xml_missions(tmp_path, {"greeting"})
    assert not catalog
    assert errors.keys() == {"greeting", "invalid"}
