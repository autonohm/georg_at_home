#!/usr/bin/env python3
"""Writes the class diagram of a package as Mermaid into its README.

Usage: python3 scripts/update_readme_diagram.py packages/pkg_<name>/<name>
       python3 scripts/update_readme_diagram.py packages/pkg_sim/sim_worlds packages/pkg_sim/sim_engine/mujoco ...
The diagram goes between <!-- diagram:start --> and <!-- diagram:end -->
in packages/pkg_<name>/README.md; sub-packages (AGENTS §4) share one diagram.
"""

import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

START = "<!-- diagram:start -->"
END = "<!-- diagram:end -->"


def class_diagram(module_dir: Path) -> str:
    """Creates a Mermaid class diagram with pyreverse.

    Args:
        module_dir: Folder of the ROS package that contains the Python module of the same name.

    Returns:
        Mermaid source of the diagram.
    """
    name = module_name(module_dir)
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(
            ["pyreverse", "--output", "mmd", "--project", name, "--output-directory", out, name],
            cwd=module_dir,
            check=True,
            capture_output=True,
        )
        return (Path(out) / f"classes_{name}.mmd").read_text().strip()


def module_name(module_dir: Path) -> str:
    """Names the Python module of a ROS package: the name in its package.xml.

    Args:
        module_dir: Folder of the ROS package, e.g. packages/pkg_sim/sim_engine/mujoco.

    Returns:
        Package name, e.g. ``sim_engine_mujoco``.
    """
    return ET.parse(module_dir / "package.xml").getroot().findtext("name")


def merge_diagrams(diagrams: list[str]) -> str:
    """Joins the class diagrams of several sub-packages into one.

    Args:
        diagrams: Mermaid sources, each starting with ``classDiagram``.

    Returns:
        One Mermaid source with a single ``classDiagram`` header.
    """
    bodies = [d.split("\n", 1)[1] for d in diagrams if "\n" in d]
    return "\n".join(["classDiagram", *bodies])


def readme_of(module_dir: Path) -> Path:
    """Finds the README of the package a ROS package folder belongs to.

    Args:
        module_dir: Folder of a ROS package, e.g. packages/pkg_sim/sim_engine/mujoco.

    Returns:
        README.md of the nearest pkg_* folder above it.
    """
    package = next(p for p in module_dir.parents if p.name.startswith("pkg_"))
    return package / "README.md"


def insert_diagram(readme: Path, diagram: str) -> None:
    """Replaces the part between the markers in the README.

    Args:
        readme: Path to the README of the package.
        diagram: Mermaid source to insert.

    Raises:
        ValueError: If the markers are missing in the README.
    """
    text = readme.read_text()
    if START not in text or END not in text:
        raise ValueError(f"Markers missing in {readme}")
    block = f"{START}\n```mermaid\n{diagram}\n```\n{END}"
    pattern = re.escape(START) + ".*?" + re.escape(END)
    readme.write_text(re.sub(pattern, lambda _: block, text, flags=re.DOTALL))


def main() -> None:
    """Reads the package paths from the command line and updates their README."""
    module_dirs = [Path(arg).resolve() for arg in sys.argv[1:]]
    readme = readme_of(module_dirs[0])
    insert_diagram(readme, merge_diagrams([class_diagram(d) for d in module_dirs]))
    print(f"Diagram updated: {readme}")


if __name__ == "__main__":
    main()
