#!/usr/bin/env python3
"""Writes the class diagram of a package as Mermaid into its README.

Usage: python3 scripts/update_readme_diagram.py packages/pkg_<name>/<name>
The diagram goes between <!-- diagram:start --> and <!-- diagram:end -->
in packages/pkg_<name>/README.md.
"""

import re
import subprocess
import sys
import tempfile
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
    name = module_dir.name
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(
            ["pyreverse", "--output", "mmd", "--project", name, "--output-directory", out, name],
            cwd=module_dir,
            check=True,
            capture_output=True,
        )
        return (Path(out) / f"classes_{name}.mmd").read_text().strip()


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
    """Reads the package path from the command line and updates the README."""
    module_dir = Path(sys.argv[1]).resolve()
    insert_diagram(module_dir.parent / "README.md", class_diagram(module_dir))
    print(f"Diagram updated: {module_dir.parent / 'README.md'}")


if __name__ == "__main__":
    main()
