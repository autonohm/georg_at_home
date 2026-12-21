#!/usr/bin/env python3
"""Check that the files a world YAML names are there, before engines and cameras start.

    python3 -m sim_worlds.world_files /root/georg_maps/Splat_library.yaml

Without this check a missing splat makes the camera fall back to plain map polygons silently.

- missing_files: files the world names that do not exist
- check: stops with the world and its missing files
"""

import os
import sys
from pathlib import Path

import yaml

WORLD_FILE_KEYS = (
    "camera_splat",
    "physics_mjcf",
)  # map YAML keys that name a file of the world volume


def missing_files(doc: dict) -> list[str]:
    """List the files a world document names that do not exist.

    Args:
        doc: Parsed world (map) YAML.
    Returns:
        Missing paths, in the order of WORLD_FILE_KEYS.
    """
    named = (doc.get(key) for key in WORLD_FILE_KEYS)
    return [path for path in named if path and not os.path.exists(path)]


def check(world: Path) -> None:
    """Stop when the world misses one of its files.

    Args:
        world: World (map) YAML file.
    Raises:
        SystemExit: A named file is missing.
    """
    missing = missing_files(yaml.safe_load(world.read_text(encoding="utf-8")) or {})
    if missing:
        raise SystemExit(
            f"world {world.name} is incomplete, missing: {', '.join(missing)} "
            "(volume georg_worlds, pkg_sim README)"
        )


def main() -> None:
    """Check the world YAML given on the command line."""
    check(Path(sys.argv[1]))
    print(f"world {Path(sys.argv[1]).name} complete")


if __name__ == "__main__":
    main()
