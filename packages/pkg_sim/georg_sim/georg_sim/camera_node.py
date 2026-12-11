#!/usr/bin/env python3
"""Render a camera (head RGB or chest RGB-D) from the true base pose and its TF mount.

- SimCamera: one node per camera; the head camera is the default, the chest camera sets a
  depth topic and its own mount (base_link -> link -> optical frame, published here)
"""

import io
import math
import os

import mujoco
import numpy as np
import tf2_ros
from nav_msgs.msg import Odometry
from PIL import Image
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import CameraInfo, CompressedImage, Image
from std_msgs.msg import String

from georg_sim import worlds
from georg_sim.camera_msgs import camera_info, depth_image, mount_transforms
from georg_sim.camera_scene import (
    add_meshes,
    add_visuals,
    depth_mm,
    free_camera,
    is_full_model,
    rotation_matrix,
)
from georg_sim.mjcf import build_mjcf
from georg_sim.sim2d_node import run_node
from georg_sim.world import World

DEFAULT_MAP = "/root/georg_maps/Arena.yaml"  # overridden by config/params.yaml


class SimCamera(Node):
    """Renders the head camera image from the simulated world."""

    def __init__(self) -> None:
        """Build the MuJoCo world and start the render timer."""
        super().__init__("sim_camera")
        p = self.declare_parameter
        map_file = p("map_file", DEFAULT_MAP).value
        self.width = p("width", 640).value
        self.height = p("height", 360).value
        self.hfov = math.radians(p("hfov_deg", 69.0).value)  # OAK-D colour camera
        rate = p("rate_hz", 10.0).value  # like the real camera
        self.frame = p("camera_frame", "oak_rgb_camera_optical_frame").value
        self.base_frame = p("base_frame", "base_footprint").value
        self.quality = p("jpeg_quality", 80).value
        # MJCF snippet with the real furniture meshes (pkg_sim/tools/arena_convert.py); the
        # box walls of the map are hidden then. Empty: <map>_visuals.xml next to the map
        visuals = p("visuals_file", "").value or worlds.visuals_for(map_file)
        self.vfov = math.degrees(2 * math.atan(math.tan(self.hfov / 2) * self.height / self.width))
        self.depth_range = p("depth_range_m", [0.2, 6.0]).value
        mount = p("mount_frames", [""]).value  # parent, link (optical frame = camera_frame)
        if mount[0]:
            self.static_tf = tf2_ros.StaticTransformBroadcaster(self)
            transforms = mount_transforms(
                (*mount, self.frame),
                p("mount_xyz", [0.0] * 3).value,
                p("mount_rpy", [0.0] * 3).value,
            )
            self.static_tf.sendTransform(transforms)

        self.renderer = None
        self._build(map_file, visuals)
        self.camera = mujoco.MjvCamera()
        self.camera.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.create_subscription(
            String,
            "sim/world",
            self._on_world,
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL),
        )

        self.base_pose = None
        self.create_subscription(Odometry, "sim/ground_truth", self._on_truth, 10)
        self.tf_buffer = tf2_ros.Buffer()
        self.tf_listener = tf2_ros.TransformListener(self.tf_buffer, self)
        topic = p("image_topic", "oak/rgb/image_raw/compressed").value
        self.pub = self.create_publisher(CompressedImage, topic, qos_profile_sensor_data)
        self.info_pub = self._optional(CameraInfo, p("info_topic", "").value)
        self.depth_pub = self._optional(Image, p("depth_topic", "").value)
        self.create_timer(1.0 / rate, self._render)
        self._warned = False
        self.get_logger().info(
            f"sim camera ready: {self.width}x{self.height} @ {rate} Hz, hfov "
            f"{math.degrees(self.hfov):.0f} deg, frame {self.frame}, map {map_file}"
        )

    def _build(self, map_file: str, visuals: str) -> None:
        """MuJoCo scene and renderer for a map (and its furniture meshes, if any)."""
        if visuals and os.path.exists(visuals) and is_full_model(visuals):
            model = mujoco.MjModel.from_xml_path(visuals)  # complete house scene (MolmoSpaces)
        else:
            xml = add_visuals(build_mjcf(World.from_yaml(map_file), (0.0, 0.0, 0.0), 0.2))
            if visuals and os.path.exists(visuals):
                xml = add_meshes(xml, visuals)
            model = mujoco.MjModel.from_xml_string(xml)
        data = mujoco.MjData(model)
        # the robot's own simulated body is not part of the camera image
        base = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "base")
        if base >= 0:
            model.geom_rgba[base][3] = 0.0
        model.vis.global_.fovy = self.vfov
        mujoco.mj_forward(model, data)
        renderer = mujoco.Renderer(model, self.height, self.width)
        if self.renderer is not None:
            self.renderer.close()
        self.model, self.data = model, data
        self.renderer = renderer
        self.map_file = map_file

    def _on_world(self, msg: String) -> None:
        """World switch of the simulator: rebuild the scene."""
        map_dir = os.path.dirname(os.path.abspath(self.map_file))
        path = worlds.resolve(msg.data, map_dir)
        if path is None or path == self.map_file:
            return
        try:
            self._build(path, worlds.visuals_for(path))
        except (OSError, ValueError, mujoco.FatalError) as exc:  # keep rendering the old world
            self.get_logger().error(f"world {msg.data}: cannot build the camera scene: {exc}")
            return
        self.get_logger().info(f"camera world switched to {msg.data}")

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
        cam_pos = np.array([t.x, t.y, t.z])
        cam_rot = rotation_matrix(r.x, r.y, r.z, r.w)
        base_pos, base_rot = self.base_pose
        position = base_pos + base_rot @ cam_pos
        forward = base_rot @ cam_rot @ np.array([0.0, 0.0, 1.0])  # optical z = viewing axis
        return position, forward

    def _render(self) -> None:
        if self.base_pose is None:
            return
        pose = self._camera_in_world()
        if pose is None:
            return
        lookat, distance, azimuth, elevation = free_camera(*pose)
        self.camera.lookat[:] = lookat
        self.camera.distance, self.camera.azimuth = distance, azimuth
        self.camera.elevation = elevation
        self.renderer.update_scene(self.data, camera=self.camera)
        pixels = self.renderer.render()
        buf = io.BytesIO()
        Image.fromarray(pixels).save(buf, format="JPEG", quality=self.quality)
        msg = CompressedImage(format="jpeg", data=buf.getvalue())
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame
        self.pub.publish(msg)
        if self.info_pub:
            info = camera_info(self.frame, self.width, self.height, self.hfov)
            info.header.stamp = msg.header.stamp
            self.info_pub.publish(info)
        if self.depth_pub:
            self.renderer.enable_depth_rendering()
            depth = self.renderer.render()
            self.renderer.disable_depth_rendering()
            image = depth_image(depth_mm(depth, *self.depth_range), self.frame)
            image.header.stamp = msg.header.stamp
            self.depth_pub.publish(image)

    def _optional(self, kind: type, topic: str):
        return self.create_publisher(kind, topic, qos_profile_sensor_data) if topic else None

    def destroy_node(self) -> None:
        """Release the OpenGL context before shutting down ROS."""
        if self.renderer is not None:
            self.renderer.close()
        super().destroy_node()


def main() -> None:
    """Start the simulated head camera."""
    run_node(SimCamera)


if __name__ == "__main__":
    main()
