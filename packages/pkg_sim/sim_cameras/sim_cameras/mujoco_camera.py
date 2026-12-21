"""Render camera images of the MuJoCo world built from a map (and its furniture meshes).

- MujocoScene: builds the scene once; render(position, rotation) gives RGB and depth in metres
"""

import os

import numpy as np

import mujoco
from sim_cameras.camera_scene import add_meshes, add_visuals, free_camera, is_full_model
from sim_worlds.mjcf import build_mjcf
from sim_worlds.scene_object import SceneObject
from sim_worlds.world import World


class MujocoScene:
    """The lit MuJoCo scene of a world, seen through one pinhole camera."""

    def __init__(self, map_file: str, visuals: str, size: tuple[int, int], vfov_deg: float) -> None:
        """Build the scene and its offscreen renderer.

        Args:
            map_file: World YAML with walls and obstacles.
            visuals: Furniture snippet or complete MJCF scene; empty for the map's boxes only.
            size: Image width and height in pixels.
            vfov_deg: Vertical field of view in degrees.
        """
        if visuals and os.path.exists(visuals) and is_full_model(visuals):
            model = mujoco.MjModel.from_xml_path(visuals)  # complete house scene
        else:
            xml = add_visuals(build_mjcf(World.from_yaml(map_file), (0.0, 0.0, 0.0), 0.2))
            if visuals and os.path.exists(visuals):
                xml = add_meshes(xml, visuals)
            model = mujoco.MjModel.from_xml_string(xml)
        self._data = mujoco.MjData(model)
        # the robot's own simulated body is not part of the camera image
        base = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "base")
        if base >= 0:
            model.geom_rgba[base][3] = 0.0
        model.vis.global_.fovy = vfov_deg
        mujoco.mj_forward(model, self._data)
        self._renderer = mujoco.Renderer(model, size[1], size[0])
        self._camera = mujoco.MjvCamera()
        self._camera.type = mujoco.mjtCamera.mjCAMERA_FREE

    def render(
        self, position: np.ndarray, rotation: np.ndarray, with_depth: bool
    ) -> tuple[np.ndarray, np.ndarray | None]:
        """Render colour and, if asked, depth from a camera pose.

        Args:
            position: Optical centre in world metres.
            rotation: Optical axes (x right, y down, z forward) as columns in the world.
            with_depth: Also render depth (a second pass).
        Returns:
            RGB image (height, width, 3) uint8 and depth along the optical axis in metres, or
            None without depth.
        """
        lookat, distance, azimuth, elevation = free_camera(position, rotation[:, 2])
        self._camera.lookat[:] = lookat
        self._camera.distance, self._camera.azimuth = distance, azimuth
        self._camera.elevation = elevation
        self._renderer.update_scene(self._data, camera=self._camera)
        pixels = self._renderer.render()
        if not with_depth:
            return pixels, None
        self._renderer.enable_depth_rendering()
        depth = self._renderer.render()
        self._renderer.disable_depth_rendering()
        return pixels, depth

    def set_objects(self, objects: list[SceneObject]) -> set[str]:
        """Draw no objects: the MuJoCo scene is the map alone, the overlay draws them.

        Args:
            objects: Objects of the world.
        Returns:
            The empty set.
        """
        del objects
        return set()

    def close(self) -> None:
        """Release the OpenGL context."""
        self._renderer.close()
