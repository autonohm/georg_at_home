#!/usr/bin/env python3
"""Preview Georg's head camera in a 3D Gaussian Splatting scene and time the renderer (P6).

Runs in the splat image (GPU), without ROS: python3 check_splat.py <scene.ply> <out_dir>.
Writes pan.jpg (eight headings), drive.jpg (frames of a straight drive) and splat_timing.json.

- main: loads the scene, renders pan and drive, measures milliseconds per frame
- standing_pose: camera position and optical axes for a heading
"""

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import torch
from gaussian_renderer.core.util_gau import load_ply
from PIL import Image

from sim_cameras.splat import SplatScene

SIZE = (640, 360)  # head camera, config/params.yaml sim_head_camera
HFOV_DEG = 69.0
HEAD_HEIGHT_M = 1.3  # optical centre above the floor
# optical axes (x right, y down, z forward) of a level camera looking along the base x axis
LEVEL = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])


def standing_pose(xy: np.ndarray, floor_z: float, yaw: float) -> tuple[np.ndarray, np.ndarray]:
    """Head camera pose of Georg standing at a place.

    Args:
        xy: Base position in scene metres.
        floor_z: Floor height in scene metres.
        yaw: Heading in radians, 0 = scene x axis.
    Returns:
        Optical centre and optical axes (as columns) in the scene.
    """
    c, s = math.cos(yaw), math.sin(yaw)
    turn = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    return np.array([xy[0], xy[1], floor_z + HEAD_HEIGHT_M]), turn @ LEVEL


def _sheet(images: list[np.ndarray], columns: int) -> Image.Image:
    rows = [np.hstack(images[i : i + columns]) for i in range(0, len(images), columns)]
    return Image.fromarray(np.vstack(rows))


def main() -> None:
    """Render pan and drive, write pictures and timing."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ply")
    ap.add_argument("out", type=Path)
    ap.add_argument("--xy", type=float, nargs=2, help="standing place; default: scene centre")
    ap.add_argument("--floor", type=float, help="floor z; default: 5th percentile of the scene")
    ap.add_argument("--frames", type=int, default=200, help="frames of the timed drive")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    xyz = np.asarray(load_ply(args.ply).xyz)
    floor = args.floor if args.floor is not None else float(np.percentile(xyz[:, 2], 5))
    xy = np.array(args.xy) if args.xy else np.median(xyz[:, :2], axis=0)
    vfov = math.degrees(2 * math.atan(math.tan(math.radians(HFOV_DEG / 2)) * SIZE[1] / SIZE[0]))
    scene = SplatScene(args.ply, SIZE, vfov)

    pan = [scene.render(*standing_pose(xy, floor, k * math.pi / 4), False)[0] for k in range(8)]
    _sheet(pan, 4).save(args.out / "pan.jpg", quality=90)

    poses = [
        standing_pose(xy + [2.0 * i / args.frames - 1.0, 0.0], floor, 0.0)
        for i in range(args.frames)
    ]
    torch.cuda.synchronize()
    start = time.perf_counter()
    drive = [scene.render(*pose, True)[0] for pose in poses]
    torch.cuda.synchronize()
    ms = (time.perf_counter() - start) * 1000.0 / args.frames
    _sheet(drive[:: max(1, args.frames // 4)][:4], 4).save(args.out / "drive.jpg", quality=90)

    timing = {
        "scene": args.ply,
        "gaussians": len(xyz),
        "gpu": torch.cuda.get_device_name(0),
        "image": list(SIZE),
        "ms_per_frame_rgb_depth": round(ms, 2),
        "fps": round(1000.0 / ms, 1),
        "gpu_mem_peak_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2),
        "place_xy": [round(float(v), 2) for v in xy],
        "floor_z": round(floor, 2),
    }
    (args.out / "splat_timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")
    print(json.dumps(timing, indent=2))


if __name__ == "__main__":
    main()
