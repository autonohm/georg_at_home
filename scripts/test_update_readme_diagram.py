from pathlib import Path

from update_readme_diagram import insert_diagram, module_name, readme_of


def test_readme_of_a_package_is_next_to_its_folder():
    assert readme_of(Path("packages/pkg_examples/examples")) == Path(
        "packages/pkg_examples/README.md"
    )


def test_readme_of_a_sub_package_is_next_to_its_package_xml(tmp_path):
    part = tmp_path / "packages" / "pkg_sim" / "sim_engine" / "mujoco"
    part.mkdir(parents=True)
    (part / "README.md").write_text("# sim_engine_mujoco")
    assert readme_of(part) == part / "README.md"


def test_module_name_comes_from_package_xml(tmp_path):
    (tmp_path / "package.xml").write_text("<package><name>sim_engine_mujoco</name></package>")
    assert module_name(tmp_path) == "sim_engine_mujoco"


def test_empty_class_diagram_keeps_markers_for_future_classes(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    empty = "## Classes\n\n<!-- diagram:start -->\n<!-- diagram:end -->\n"
    readme.write_text(empty)
    insert_diagram(readme, "classDiagram\n  class Example")
    assert "```mermaid\nclassDiagram\n  class Example\n```" in readme.read_text()
    insert_diagram(readme, "classDiagram")
    assert readme.read_text() == empty
