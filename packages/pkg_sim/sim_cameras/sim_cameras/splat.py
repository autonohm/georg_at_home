"""Render camera images of a 3D Gaussian Splatting scene (.ply) on the GPU.

Wraps gaussian_renderer (MIT, the renderer of DISCOVERSE) for one pinhole camera. Needs PyTorch
with CUDA, so it is only installed in the splat image (pkg_sim/Dockerfile.splat).

- SplatScene: loads a scene once; render(position, rotation) gives RGB and depth in metres;
  cut_objects cuts the map's objects out of it, set_objects moves them with their pose
"""

import numpy as np
import torch
from gaussian_renderer.core.gaussiandata import GaussianData
from gaussian_renderer.core.gs_renderer import GSRenderer

from sim_cameras.object_splats import cut_splat, patch_footprint
from sim_worlds.scene_object import SceneObject

CUT_MARGIN_M = 0.02  # object labels are tight boxes
PATCH_SEED = 7  # the same patch on every start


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
        self._parts: list[str] = []  # objects cut out of the splat, in renderer order

    def set_objects(self, objects: list[SceneObject]) -> set[str]:
        """Move the objects that are part of the splat (see cut_objects).

        Args:
            objects: Objects in the map frame at their current pose.
        Returns:
            Names of the objects the splat draws; the others are left to the overlay.
        """
        by_name = {obj.name: obj for obj in objects}
        moved = [by_name[name] for name in self._parts if name in by_name]
        if len(moved) == len(self._parts) and moved:
            position = np.array([(o.x, o.y, o.z) for o in moved]) + self._floor
            quat = np.array([o.orientation for o in moved])
            self._renderer.update_gaussian_properties(position, quat, scalar_first=False)
        return set(self._parts) & set(by_name)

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

    def cut_objects(
        self, objects: list[SceneObject], cut_boxes: dict[str, tuple[np.ndarray, np.ndarray]]
    ) -> None:
        """Cut objects out of the splat, so they can move, and patch the holes under them.

        Args:
            objects: The map's objects at their pose in the recording.
            cut_boxes: Wider boxes (map frame, lower and upper corner) for objects that carry
                more than their own box, e.g. the flowers in a vase.
        """
        recorded = self._renderer.gaussians_all["background"]
        centres, boxes = {}, {}
        for obj in objects:
            centres[obj.name] = np.array([obj.x, obj.y, obj.z]) + self._floor
            half = np.array(obj.size) / 2
            lo, hi = cut_boxes.get(
                obj.name,
                (centres[obj.name] - half - self._floor, centres[obj.name] + half - self._floor),
            )
            boxes[obj.name] = (np.asarray(lo) + self._floor, np.asarray(hi) + self._floor)
        background, cut = cut_splat(recorded.xyz, boxes, CUT_MARGIN_M)
        self._parts = [name for name, part in cut.items() if len(part)]
        rng = np.random.default_rng(PATCH_SEED)
        patches = [
            patch_footprint(recorded.xyz, background, boxes[n], CUT_MARGIN_M, rng)
            for n in self._parts
        ]
        sources = np.concatenate([background, *(s for s, _ in patches)]).astype(int)
        scene = {"background": _take(recorded, sources)}
        scene["background"].xyz[len(background) :] = np.concatenate(
            [np.empty((0, 3)), *(p for _, p in patches)]
        )
        for name in self._parts:
            scene[name] = _take(recorded, cut[name])
            scene[name].xyz = scene[name].xyz - centres[name]  # moved by the object's pose
        self._renderer.init_gaussian_data(scene)
        ends = np.cumsum([len(part.xyz) for part in scene.values()])
        self._renderer.set_objects_mapping(
            [(name, ends[i], ends[i + 1]) for i, name in enumerate(self._parts)]
        )

    def close(self) -> None:
        """Free the GPU memory of the scene."""
        self._renderer = None
        torch.cuda.empty_cache()


def _take(gaussians: GaussianData, index: np.ndarray) -> GaussianData:
    return GaussianData(
        gaussians.xyz[index].copy(),
        gaussians.rot[index],
        gaussians.scale[index],
        gaussians.opacity[index],
        gaussians.sh[index],
    )
