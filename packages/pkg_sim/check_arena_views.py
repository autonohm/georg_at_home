#!/usr/bin/env python3
"""Render overview pictures of a world's camera scene: from above and from the four corners (P4 gate).

- views: camera poses that frame the map of a world YAML
- main: one PNG per view
"""

import argparse
from pathlib import Path

import mujoco
import yaml
from PIL import Image

SIZE_PX = 960
CORNER_ELEVATION_DEG = -35.0


def views(map_info: dict) -> dict[str, tuple[list[float], float, float, float]]:
    """Free-camera poses that show the whole map.

    Args:
        map_info: ``map`` block of a world YAML (origin, width_m, height_m).
    Returns:
        View name -> (look-at point in metres, distance in metres, azimuth and elevation in degrees).
    """
    width, height = map_info["width_m"], map_info["height_m"]
    centre = [map_info["origin"][0] + width / 2, map_info["origin"][1] + height / 2]
    span = max(width, height)
    corner = {
        f"corner_{az}": ([*centre, 0.4], span, float(az), CORNER_ELEVATION_DEG)
        for az in (45, 135, 225, 315)
    }
    return {"top": ([*centre, 0.0], 1.3 * span, 90.0, -89.9), **corner}


def _render(model: mujoco.MjModel, data: mujoco.MjData, poses: dict, prefix: Path) -> None:
    renderer = mujoco.Renderer(model, SIZE_PX, SIZE_PX)
    for name, (lookat, distance, azimuth, elevation) in poses.items():
        camera = mujoco.MjvCamera()
        camera.lookat[:], camera.distance = lookat, distance
        camera.azimuth, camera.elevation = azimuth, elevation
        renderer.update_scene(data, camera)
        Image.fromarray(renderer.render()).save(f"{prefix}_{name}.png")
        print(f"{prefix}_{name}.png")


def main() -> None:
    """Render every view of the world's camera scene into the output directory."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("world_file", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    world = yaml.safe_load(args.world_file.read_text(encoding="utf-8"))
    model = mujoco.MjModel.from_xml_path(world["camera_scene"])
    model.vis.global_.offwidth = model.vis.global_.offheight = SIZE_PX
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    _render(model, data, views(world["map"]), args.output_dir / args.world_file.stem)


if __name__ == "__main__":
    main()
