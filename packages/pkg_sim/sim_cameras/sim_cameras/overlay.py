"""Draw the objects of the world into a camera image, so the detector sees them.

The splat scene is a recording: objects put into the sim are not in it. MuJoCo renders them
(3D scans of Google Scanned Objects) from the same camera; a depth test merges both images.

- ObjectOverlay: MuJoCo scene of the objects, moved to their pose without a rebuild;
  render(position, rotation) gives RGB and depth
- composite: an image where the rendered objects are nearer than the scene
"""

import numpy as np

import mujoco
from sim_cameras.camera_scene import free_camera
from sim_worlds.scene_object import SceneObject

EXTENT_M = 10.0  # MuJoCo scales near and far plane with the model extent; objects are tiny


class ObjectOverlay:
    """The objects of the world, rendered alone through one pinhole camera."""

    def __init__(
        self, models_dir: str, models: dict[str, str], size: tuple[int, int], vfov_deg: float
    ) -> None:
        """Remember where the meshes are; nothing is drawn before set_objects.

        Args:
            models_dir: Folder with one folder per model (model.obj, texture.png).
            models: Class id -> model folder; objects of other classes are not drawn.
            size: Image width and height in pixels.
            vfov_deg: Vertical field of view in degrees.
        """
        self._dir, self._models = models_dir, models
        self._size, self._vfov = size, vfov_deg
        self._renderer: mujoco.Renderer | None = None
        self._data: mujoco.MjData | None = None
        self._shown: list[tuple[str, str]] = []  # name and class of the drawn objects
        self._camera = mujoco.MjvCamera()
        self._camera.type = mujoco.mjtCamera.mjCAMERA_FREE

    def set_objects(self, objects: list[SceneObject]) -> None:
        """Draw the objects that have a model at their pose; a new set rebuilds the scene.

        Args:
            objects: Objects in the map frame; z is the centre of their box.
        """
        shown = [o for o in objects if o.category in self._models]
        if [(o.name, o.category) for o in shown] != self._shown:
            self.close()
            self._shown = [(o.name, o.category) for o in shown]
            if not shown:
                return
            model = self._spec(shown).compile()
            self._data = mujoco.MjData(model)
            self._renderer = mujoco.Renderer(model, self._size[1], self._size[0])
        for i, obj in enumerate(shown):  # the bodies are mocap bodies in this order
            self._data.mocap_pos[i] = (obj.x, obj.y, obj.z)
            x, y, z, w = obj.orientation
            self._data.mocap_quat[i] = (w, x, y, z)
        if shown:
            mujoco.mj_forward(self._renderer.model, self._data)

    def render(
        self, position: np.ndarray, rotation: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray] | None:
        """Render the objects alone from a camera pose.

        Args:
            position: Optical centre in map metres.
            rotation: Optical axes (x right, y down, z forward) as columns in the map.
        Returns:
            RGB image and depth in metres (inf where no object is), or None without objects.
        """
        if self._renderer is None:
            return None
        lookat, distance, azimuth, elevation = free_camera(position, rotation[:, 2])
        self._camera.lookat[:] = lookat
        self._camera.distance, self._camera.azimuth = distance, azimuth
        self._camera.elevation = elevation
        self._renderer.update_scene(self._data, camera=self._camera)
        pixels = self._renderer.render()
        self._renderer.enable_depth_rendering()
        depth = self._renderer.render()
        self._renderer.disable_depth_rendering()
        far = self._renderer.model.vis.map.zfar * EXTENT_M
        return pixels, np.where(depth < 0.99 * far, depth, np.inf)

    def close(self) -> None:
        """Release the OpenGL context of the current scene."""
        if self._renderer is not None:
            self._renderer.close()
        self._renderer = None
        self._shown = []

    def _spec(self, objects: list[SceneObject]) -> mujoco.MjSpec:
        spec = mujoco.MjSpec()
        spec.stat.extent = EXTENT_M
        spec.visual.global_.fovy = self._vfov
        spec.visual.global_.offwidth, spec.visual.global_.offheight = self._size
        spec.visual.headlight.ambient = [0.6, 0.6, 0.6]
        for folder in sorted({self._models[o.category] for o in objects}):
            path = f"{self._dir}/{folder}"
            spec.add_texture(
                name=folder, type=mujoco.mjtTexture.mjTEXTURE_2D, file=f"{path}/texture.png"
            )
            material = spec.add_material(name=folder)
            material.textures[mujoco.mjtTextureRole.mjTEXROLE_RGB] = folder
            spec.add_mesh(name=folder, file=f"{path}/model.obj")
        for obj in objects:
            folder = self._models[obj.category]
            # the scans stand on z = 0 with their centre on the z axis; the body is the box centre
            body = spec.worldbody.add_body(mocap=True)
            body.add_geom(
                type=mujoco.mjtGeom.mjGEOM_MESH,
                meshname=folder,
                material=folder,
                pos=[0.0, 0.0, -obj.size[2] / 2],
            )
        return spec


def composite(
    rgb: np.ndarray, depth: np.ndarray, over_rgb: np.ndarray, over_depth: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Lay the rendered objects over a camera image where they are nearer.

    Args:
        rgb: Camera image (height, width, 3).
        depth: Its depth in metres; 0 where the scene has nothing.
        over_rgb: Rendered objects, same size.
        over_depth: Their depth in metres; inf or 0 where no object is.
    Returns:
        The merged image and depth.
    """
    has_object = np.isfinite(over_depth) & (over_depth > 0)
    nearer = has_object & ((depth <= 0) | (over_depth < depth))
    return np.where(nearer[..., None], over_rgb, rgb), np.where(nearer, over_depth, depth)
