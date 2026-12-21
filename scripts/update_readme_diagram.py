#!/usr/bin/env python3
"""Writes the class diagram of a package as Mermaid into its README.

Usage: python3 scripts/update_readme_diagram.py packages/pkg_<name>/<name> [more ROS package folders]
The diagram goes between <!-- diagram:start --> and <!-- diagram:end --> in
packages/pkg_<name>/README.md; a sub-package (AGENTS §4) has its own README next to package.xml.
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


def readme_of(module_dir: Path) -> Path:
    """Finds the README that shows the classes of a ROS package folder.

    Args:
        module_dir: Folder of a ROS package, e.g. packages/pkg_sim/sim_engine/mujoco.

    Returns:
        README.md next to it for a sub-package, else the one of the nearest pkg_* folder above.
    """
    if (module_dir / "README.md").exists():
        return module_dir / "README.md"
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
    # Pyreverse emits only the header for modules without classes. Mermaid rejects it.
    body = "" if diagram == "classDiagram" else f"```mermaid\n{diagram}\n```\n"
    block = f"{START}\n{body}{END}"
    pattern = re.escape(START) + ".*?" + re.escape(END)
    readme.write_text(re.sub(pattern, lambda _: block, text, flags=re.DOTALL))


def main() -> None:
    """Reads the package paths from the command line and updates their README."""
    for module_dir in [Path(arg).resolve() for arg in sys.argv[1:]]:
        readme = readme_of(module_dir)
        insert_diagram(readme, class_diagram(module_dir))
        print(f"Diagram updated: {readme}")


if __name__ == "__main__":
    main()
