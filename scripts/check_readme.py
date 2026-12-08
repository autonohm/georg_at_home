#!/usr/bin/env python3
"""Checks that every package README has the same structure and stays short.

Called by pre-commit with the changed README files. Diagram blocks do not count
towards the length.
"""

import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = ("## Flow", "## Classes", "## Interfaces", "## Parameters", "## Run")
DIAGRAM_MARKERS = ("<!-- diagram:start -->", "<!-- diagram:end -->")
MAX_TEXT_LINES = 45


def problems(readme: Path) -> list[str]:
    """Collects every deviation of a README from the template.

    Args:
        readme: Path to the README of a package.

    Returns:
        One message per deviation, empty if the README is fine.
    """
    text = readme.read_text()
    found = [line for line in text.splitlines() if line.startswith("## ")]
    errors = []
    if tuple(found) != REQUIRED_SECTIONS:
        errors.append(f"sections must be exactly: {', '.join(REQUIRED_SECTIONS)}")
    if not all(marker in text for marker in DIAGRAM_MARKERS):
        errors.append("diagram markers missing")
    if not re.search(r"^Owner: [^<\s]", text, flags=re.MULTILINE):
        errors.append("'Owner: <name>' line missing or still a placeholder")
    without_diagrams = re.sub(r"```mermaid.*?```", "", text, flags=re.DOTALL)
    text_lines = len([line for line in without_diagrams.splitlines() if line.strip()])
    if text_lines > MAX_TEXT_LINES:
        errors.append(f"too long: {text_lines} lines without diagrams (max. {MAX_TEXT_LINES})")
    return errors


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
