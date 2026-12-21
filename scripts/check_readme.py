#!/usr/bin/env python3
"""Checks that every package README has the same structure and stays short.

Called by pre-commit with the changed README files. Diagram blocks do not count
towards the length. A package with sub-packages (AGENTS §4) has an overview README
with a ``## Parts`` table; every part linked there has a README of its own.

- problems: every deviation of one README from the template
- parts_of: the part READMEs an overview README links to
- package_text: a package README with the READMEs of its parts
"""

import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = ("## Flow", "## Classes", "## Interfaces", "## Parameters", "## Run")
OVERVIEW_SECTIONS = ("## Parts", "## Flow", "## Run")
DIAGRAM_MARKERS = ("<!-- diagram:start -->", "<!-- diagram:end -->")
MAX_TEXT_LINES = 45


def problems(readme: Path) -> list[str]:
    """Collects every deviation of a README from the template.

    Args:
        readme: Path to a README below packages/.

    Returns:
        One message per deviation, empty if the README is fine or is no package README.
    """
    text = readme.read_text()
    found = tuple(line for line in text.splitlines() if line.startswith("## "))
    if is_overview(text):
        errors = [] if found == OVERVIEW_SECTIONS else [_sections_error(OVERVIEW_SECTIONS)]
    elif readme.parent.parent.name == "packages" or _is_part(readme):
        errors = [] if found == REQUIRED_SECTIONS else [_sections_error(REQUIRED_SECTIONS)]
        if not all(marker in text for marker in DIAGRAM_MARKERS):
            errors.append("diagram markers missing")
    else:
        return []  # e.g. assets/README.md or a vendored README: not a package README
    if not re.search(r"^Owner: [^<\s]", text, flags=re.MULTILINE):
        errors.append("'Owner: <name>' line missing or still a placeholder")
    without_diagrams = re.sub(r"```mermaid.*?```", "", text, flags=re.DOTALL)
    text_lines = len([line for line in without_diagrams.splitlines() if line.strip()])
    if text_lines > MAX_TEXT_LINES:
        errors.append(f"too long: {text_lines} lines without diagrams (max. {MAX_TEXT_LINES})")
    return errors


def is_overview(text: str) -> bool:
    """Tells whether a README is the overview of a package with sub-packages.

    Args:
        text: Text of a README.

    Returns:
        True if it has a ``## Parts`` section.
    """
    return re.search(r"^## Parts$", text, flags=re.MULTILINE) is not None


def parts_of(readme: Path) -> list[Path]:
    """Lists the part READMEs the ``## Parts`` section of an overview README links to.

    Args:
        readme: README.md of a pkg_* folder.

    Returns:
        Paths of the linked READMEs, empty if the README has no Parts section.
    """
    section = re.search(r"^## Parts\n(.*?)(?=^## |\Z)", readme.read_text(), re.M | re.S)
    links = re.findall(r"\]\(([^)]+/README\.md)\)", section.group(1)) if section else []
    return [readme.parent / link for link in links]


def package_text(readme: Path) -> str:
    """Reads a package README followed by the READMEs of its parts.

    Args:
        readme: README.md of a pkg_* folder; it may be missing.

    Returns:
        The joined texts, "" without README.
    """
    if not readme.exists():
        return ""
    parts = [part.read_text(encoding="utf-8") for part in parts_of(readme)]
    return "\n".join([readme.read_text(encoding="utf-8"), *parts])


def _is_part(readme: Path) -> bool:
    package_readme = next(
        (p / "README.md" for p in readme.parents if p.parent.name == "packages"), None
    )
    if package_readme is None or not package_readme.exists():
        return False
    return readme.resolve() in [part.resolve() for part in parts_of(package_readme)]


def _sections_error(sections: tuple[str, ...]) -> str:
    return f"sections must be exactly: {', '.join(sections)}"


def main() -> int:
    """Checks all READMEs given on the command line.

    Returns:
        0 if all are fine, otherwise 1.
    """
    failed = False
    for path in sys.argv[1:]:
        for error in problems(Path(path)):
            print(f"{path}: {error}")
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
