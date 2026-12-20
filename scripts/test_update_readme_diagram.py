from pathlib import Path

from update_readme_diagram import merge_diagrams, module_name, readme_of


def test_readme_of_a_package_is_next_to_its_folder():
    assert readme_of(Path("packages/pkg_examples/examples")) == Path(
        "packages/pkg_examples/README.md"
    )


def test_readme_of_a_sub_package_is_the_one_of_its_pkg_folder():
    assert readme_of(Path("packages/pkg_sim/sim_engine/mujoco")) == Path(
        "packages/pkg_sim/README.md"
    )


def test_merge_keeps_one_header_and_every_class():
    merged = merge_diagrams(["classDiagram\n  class A {\n  }", "classDiagram\n  class B {\n  }"])
    assert merged == "classDiagram\n  class A {\n  }\n  class B {\n  }"


def test_module_name_comes_from_package_xml(tmp_path):
    (tmp_path / "package.xml").write_text("<package><name>sim_engine_mujoco</name></package>")
    assert module_name(tmp_path) == "sim_engine_mujoco"
