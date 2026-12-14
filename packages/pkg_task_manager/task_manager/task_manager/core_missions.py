"""Catalogs BehaviorTree.CPP missions from a directory.

- xml_missions: discovers runnable IDs and describes malformed catalog entries.
"""

import re
from collections.abc import Collection
from pathlib import Path
from xml.etree import ElementTree

MISSION_ID = re.compile(r"[a-z][a-z0-9_]*")


def xml_missions(
    directory: Path, reserved: Collection[str]
) -> tuple[dict[str, Path], dict[str, str]]:
    """Read fresh mission metadata from the configured directory.

    Args:
        directory: Directory containing one XML file per mission.
        reserved: Mission IDs provided by the Python catalog.

    Returns:
        Valid IDs mapped to files and rejected IDs mapped to error descriptions.
    """
    missions, errors = {}, {}
    for file in sorted(directory.glob("*.xml")):
        try:
            _read_main_tree(file, reserved)
        except (ElementTree.ParseError, OSError, ValueError) as error:
            errors[file.stem] = f"{file.name}: {error}"
        else:
            missions[file.stem] = file
    return missions, errors


def _read_main_tree(file: Path, reserved: Collection[str]) -> None:
    mission_id = file.stem
    if not MISSION_ID.fullmatch(mission_id) or mission_id in reserved:
        raise ValueError("invalid or duplicate mission ID")
    root = ElementTree.parse(file).getroot()
    if root.tag != "root" or root.get("BTCPP_format") != "4":
        raise ValueError("expected BehaviorTree.CPP XML format 4")
    if root.get("main_tree_to_execute", mission_id) != mission_id:
        raise ValueError("main_tree_to_execute must match the filename")
    ids = [tree.get("ID") for tree in root.findall("BehaviorTree")]
    if mission_id not in ids or len(ids) != len(set(ids)) or None in ids:
        raise ValueError("expected unique tree IDs and a main tree matching the filename")
