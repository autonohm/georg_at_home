"""Render camera images of a 3D Gaussian Splatting scene (.ply) on the GPU.

Wraps gaussian_renderer (MIT, the renderer of DISCOVERSE) for one pinhole camera. Needs PyTorch
with CUDA, so it is only installed in the splat image (pkg_sim/Dockerfile.splat).

- SplatScene: loads a scene once; render(position, rotation) gives RGB and depth in metres
"""

import numpy as np
import torch
from gaussian_renderer.core.gs_renderer import GSRenderer


class SplatScene:
    """A splat scene on the GPU, seen through one pinhole camera with square pixels."""

    def __init__(
        self, ply_file: str, size: tuple[int, int], vfov_deg: float, floor_z: float = 0.0
    ) -> None:
        """Load the scene onto the GPU.

        Args:
            ply_file: Splat file, standard 3DGS or SuperSplat-compressed .ply.
            size: Image width and height in pixels.
            vfov_deg: Vertical field of view in degrees.
            floor_z: Height of the floor in the splat in metres (the map floor is z = 0).
        """
        self._renderer = GSRenderer({"background": ply_file})
        self._size = size
        self._fovy = np.array([vfov_deg], dtype=float)
        self._floor = np.array([0.0, 0.0, floor_z])

    @torch.no_grad()
    def render(
        self, position: np.ndarray, rotation: np.ndarray, with_depth: bool
    ) -> tuple[np.ndarray, np.ndarray | None]:
        """Render colour and, if asked, depth from a camera pose.

        Args:
            position: Optical centre in map metres.
            rotation: Optical axes (x right, y down, z forward) as columns in the world.
            with_depth: Also return depth (computed in the same pass anyway).
        Returns:
            RGB image (height, width, 3) uint8 and depth along the optical axis in metres, or
            None without depth; empty pixels are black with depth 0.
        """
        rgb, depth = self._renderer.render_batch(
            (np.asarray(position, dtype=float) + self._floor).reshape(1, 3),
            np.asarray(rotation, dtype=float).reshape(1, 9),
            self._size[1],
            self._size[0],
            self._fovy,
            y_up=False,  # the optical frame already is the OpenCV camera frame
        )
        pixels = (rgb[0].clamp(0.0, 1.0) * 255.0).to(torch.uint8).cpu().numpy()
        return pixels, depth[0, ..., 0].float().cpu().numpy() if with_depth else None

    def close(self) -> None:
        """Free the GPU memory of the scene."""
        self._renderer = None
        torch.cuda.empty_cache()
