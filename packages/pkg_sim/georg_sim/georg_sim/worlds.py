"""Worlds of the simulation: the map YAMLs in GEORG_MAP_DIR and their camera visuals.

A world is a map YAML (pkg_slam/maps) with walls/obstacles; optional ``<name>_visuals.xml``
next to it holds furniture meshes for the camera (pkg_sim/tools), or the YAML names a complete
camera scene under ``camera_scene`` (MolmoSpaces houses, georg_sim.molmo_world) or a 3D Gaussian
Splatting scene under ``camera_splat`` (georg_sim.splat). Switching the world at
runtime: publish the file name on ``/sim/set_world`` (std_msgs/String), e.g. from the
Lichtblick panel; the simulator publishes the current world on ``/sim/world`` and the
choices on ``/sim/worlds`` (JSON list), both latched.
"""

import json
import os

import yaml

# converted RoboCup@Home arena: meshes are generated and mounted separately (not in git)
SPECIAL_VISUALS = {"Arena_AtHome.yaml": "/root/arena/arena_visuals.xml"}


def list_worlds(map_dir: str) -> list[str]:
    """List readable maps that contain polygons.

    Args:
        map_dir: Map directory.
    Returns:
        Sorted filenames.
    """
    names = []
    try:
        entries = sorted(os.listdir(map_dir))
    except OSError:
        return names
    for name in entries:
        if not name.endswith(".yaml"):
            continue
        try:
            with open(os.path.join(map_dir, name), encoding="utf-8") as fh:
                if "polygons:" in fh.read():
                    names.append(name)
        except OSError:
            continue
    return names


def resolve(name: str, map_dir: str) -> str | None:
    """Resolve a requested filename inside the map directory.

    Args:
        name: Requested world name or path.
        map_dir: Map directory.
    Returns:
        Path to a known map, or None.
    """
    name = os.path.basename(str(name).strip())
    if name and not name.endswith(".yaml"):
        name += ".yaml"
    return os.path.join(map_dir, name) if name in list_worlds(map_dir) else None


def visuals_for(map_file: str) -> str:
    """Locate the camera scene for a map.

    Args:
        map_file: World YAML filename.
    Returns:
        Scene XML path or an empty string.
    """
    scene = _map_entry(map_file, "camera_scene")
    if scene:
        return scene if os.path.exists(scene) else ""
    special = SPECIAL_VISUALS.get(os.path.basename(map_file))
    if special:
        return special if os.path.exists(special) else ""
    path = map_file[: -len(".yaml")] + "_visuals.xml" if map_file.endswith(".yaml") else ""
    return path if path and os.path.exists(path) else ""


def splat_for(map_file: str) -> str:
    """Locate the 3D Gaussian Splatting scene a map names under ``camera_splat``.

    Args:
        map_file: World YAML filename.
    Returns:
        Path of the splat file (.ply) or an empty string if none is named or it is missing.
    """
    splat = _map_entry(map_file, "camera_splat")
    return splat if splat and os.path.exists(splat) else ""


def splat_floor_for(map_file: str) -> float:
    """Read where the floor lies in the splat (``camera_splat_floor_z``); the map floor is z = 0.

    Args:
        map_file: World YAML filename.
    Returns:
        Floor height in splat metres, 0.0 if the map names none.
    """
    return float(_map_entry(map_file, "camera_splat_floor_z") or 0.0)


def worlds_json(map_dir: str) -> str:
    """Encode the available world filenames.

    Args:
        map_dir: Map directory.
    Returns:
        JSON array for the world list topic.
    """
    return json.dumps(list_worlds(map_dir))


def _map_entry(map_file: str, key: str) -> str:
    try:
        with open(map_file, encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
    except OSError:
        return ""
    return str(data.get(key) or "")
