#!/usr/bin/env python3
"""Render one camera of the camera list (config/params.yaml) from the true base pose and TF.

With ``image: splat`` the image comes from the world's 3D Gaussian Splatting scene (map key
``camera_splat``, GPU image only); a world without one, and ``image: engine``, use the MuJoCo
scene of the map.

- SimCamera: one node per camera (sim_<name>_camera), the chest camera with a depth topic and
  its own mount (base_link -> link -> optical frame, published here)
- objects (sim/objects) move as their part of the splat; others are drawn in by depth
"""

import math

import numpy as np
import tf2_ros
import yaml
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import CameraInfo, CompressedImage, Image
from std_msgs.msg import String
from vision_msgs.msg import Detection3DArray

import mujoco
from sim_cameras.camera_msgs import camera_info, compressed_image, depth_image, mount_transforms
from sim_cameras.camera_scene import depth_mm, optical_pose, rotation_matrix
from sim_cameras.mujoco_camera import MujocoScene
from sim_cameras.overlay import ObjectOverlay, composite
from sim_worlds import worlds
from sim_worlds.node import run_node
from sim_worlds.object_msgs import from_detections
from sim_worlds.scene_object import scene_objects

DEFAULT_MAP = "/root/georg_maps/Arena.yaml"  # overridden by config/params.yaml


class SimCamera(Node):
    """Renders the head camera image from the simulated world."""

    def __init__(self) -> None:
        """Build the scene of the world and start the render timer."""
        super().__init__("sim_head_camera")
        p = self.declare_parameter
        map_file = p("map_file", DEFAULT_MAP).value
        self.maps_dir = p("maps_dir", "/root/georg_maps").value
        self.image = p("image", "splat").value  # splat or engine (GEORG_CAMERA)
        self.width, self.height = p("width", 640).value, p("height", 360).value
        self.hfov = math.radians(p("hfov_deg", 69.0).value)  # OAK-D colour camera
        self.frame = p("camera_frame", "oak_rgb_camera_optical_frame").value
        self.base_frame = p("base_frame", "base_footprint").value
        self.quality = p("jpeg_quality", 80).value
        self.vfov = math.degrees(2 * math.atan(math.tan(self.hfov / 2) * self.height / self.width))
        self.depth_range = p("depth_range_m", [0.2, 6.0]).value
        self._mount(p("mount_frames", [""]).value)
        self.scene = None
        # MJCF snippet with the real furniture meshes (pkg_sim/tools/arena_convert.py); the
        # box walls of the map are hidden then. Empty: <map>_visuals.xml next to the map
        self._build(map_file, p("visuals_file", "").value or worlds.visuals_for(map_file))
        # "class:folder" pairs: 3D scans the objects of that class are drawn with
        models = dict(pair.split(":", 1) for pair in p("object_models", [""]).value if pair)
        size = (self.width, self.height)
        self.overlay = ObjectOverlay(
            p("object_models_dir", "/root/objects").value, models, size, self.vfov
        )
        self.base_pose = None
        self.tf_buffer = tf2_ros.Buffer()
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer, self)
        self._interfaces(p("image_topic", "oak/rgb/image_raw/compressed").value)
        rate = p("rate_hz", 10.0).value  # like the real camera
        self.create_timer(1.0 / rate, self._render)
        self._warned = False
        self.get_logger().info(
            f"sim camera ready: {self.width}x{self.height} @ {rate} Hz, hfov "
            f"{math.degrees(self.hfov):.0f} deg, frame {self.frame}, map {map_file}"
        )

    def _mount(self, frames: list[str]) -> None:
        """Publish the camera mount (parent, link, optical frame) if the list names one."""
        if not frames[0]:
            return
        self.static_tf = tf2_ros.StaticTransformBroadcaster(self)
        p = self.declare_parameter
        xyz, rpy = p("mount_xyz", [0.0] * 3).value, p("mount_rpy", [0.0] * 3).value
        self.static_tf.sendTransform(mount_transforms((*frames, self.frame), xyz, rpy))

    def _interfaces(self, image_topic: str) -> None:
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(String, "sim/world", self._on_world, latched)
        self.create_subscription(Detection3DArray, "sim/objects", self._on_objects, latched)
        self.create_subscription(Odometry, "sim/ground_truth", self._on_truth, 10)
        self.pub = self.create_publisher(CompressedImage, image_topic, qos_profile_sensor_data)
        self.info_pub = self._optional(CameraInfo, self.declare_parameter("info_topic", "").value)
        self.depth_pub = self._optional(Image, self.declare_parameter("depth_topic", "").value)

    def _build(self, map_file: str, visuals: str) -> None:
        """Splat scene of a map if it names one, else its MuJoCo scene (furniture meshes)."""
        size, splat = (self.width, self.height), worlds.splat_for(map_file)
        if self.image == "splat" and not splat:
            self.get_logger().warn(f"{map_file} has no splat: MuJoCo image instead")
        if splat and self.image == "splat":
            # torch and gsplat exist only in the splat image; the MuJoCo camera needs neither
            from sim_cameras.splat import SplatScene  # pylint: disable=import-outside-toplevel

            scene = SplatScene(splat, size, self.vfov, worlds.splat_floor_for(map_file))
            with open(map_file, encoding="utf-8") as stream:  # objects where the splat has them
                doc = yaml.safe_load(stream) or {}
            entries = (doc.get("scene_objects") or {}).items()
            wider = {
                name: tuple(map(np.array, e["cut_box_m"]))
                for name, e in entries
                if "cut_box_m" in e
            }
            scene.cut_objects(scene_objects(doc), wider)
        else:
            scene = MujocoScene(map_file, visuals, size, self.vfov)
        if self.scene is not None:
            self.scene.close()
        self.scene = scene
        self.map_file = map_file
        self.get_logger().info(f"camera scene: {splat or 'MuJoCo'}")

    def _on_world(self, msg: String) -> None:
        """World switch of the simulator: rebuild the scene."""
        path = worlds.resolve(msg.data, self.maps_dir)
        if path is None or path == self.map_file:
            return
        try:
            self._build(path, worlds.visuals_for(path))
        except (OSError, ValueError, mujoco.FatalError) as exc:  # keep rendering the old world
            self.get_logger().error(f"world {msg.data}: cannot build the camera scene: {exc}")
            return
        self.get_logger().info(f"camera world switched to {msg.data}")

    def _on_objects(self, msg: Detection3DArray) -> None:
        objects = from_detections(msg)
        in_scene = self.scene.set_objects(objects)
        self.overlay.set_objects([obj for obj in objects if obj.name not in in_scene])

    def _on_truth(self, msg: Odometry) -> None:
        p, q = msg.pose.pose.position, msg.pose.pose.orientation
        self.base_pose = (np.array([p.x, p.y, p.z]), rotation_matrix(q.x, q.y, q.z, q.w))

    def _camera_in_world(self) -> tuple | None:
        try:
            tf = self.tf_buffer.lookup_transform(self.base_frame, self.frame, Time())
        except (
            tf2_ros.LookupException,
            tf2_ros.ConnectivityException,
            tf2_ros.ExtrapolationException,
        ) as exc:
            if not self._warned:
                self.get_logger().warn(f"no tf {self.base_frame} -> {self.frame} yet: {exc}")
                self._warned = True
            return None
        t, r = tf.transform.translation, tf.transform.rotation
        mount = (np.array([t.x, t.y, t.z]), rotation_matrix(r.x, r.y, r.z, r.w))
        return optical_pose(*self.base_pose, *mount)

    def _render(self) -> None:
        if self.base_pose is None:
            return
        pose = self._camera_in_world()
        if pose is None:
            return
        objects = self.overlay.render(*pose)
        pixels, depth = self.scene.render(*pose, with_depth=bool(self.depth_pub or objects))
        if objects is not None:
            pixels, depth = composite(pixels, depth, *objects)
        msg = compressed_image(pixels, self.frame, self.quality)
        msg.header.stamp = self.get_clock().now().to_msg()
        self.pub.publish(msg)
        if self.info_pub:
            info = camera_info(self.frame, self.width, self.height, self.hfov)
            info.header.stamp = msg.header.stamp
            self.info_pub.publish(info)
        if self.depth_pub:
            image = depth_image(depth_mm(depth, *self.depth_range), self.frame)
            image.header.stamp = msg.header.stamp
            self.depth_pub.publish(image)

    def _optional(self, kind: type, topic: str):
        return self.create_publisher(kind, topic, qos_profile_sensor_data) if topic else None

    def destroy_node(self) -> None:
        """Release the renderer (OpenGL context or GPU memory) before shutting down ROS."""
        if self.scene is not None:
            self.scene.close()
        self.overlay.close()
        super().destroy_node()


def main() -> None:
    """Start the simulated head camera."""
    run_node(SimCamera)


if __name__ == "__main__":
    main()
