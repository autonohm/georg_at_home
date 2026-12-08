#!/usr/bin/env python3
"""Render the head camera from the true base pose and its TF mount."""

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
from sensor_msgs.msg import CompressedImage
from std_msgs.msg import String

from georg_sim import worlds
from georg_sim.camera_scene import add_meshes, add_visuals, free_camera, rotation_matrix
from georg_sim.mjcf import build_mjcf
from georg_sim.sim2d_node import run_node
from georg_sim.world import World

DEFAULT_MAP = os.path.join(os.environ.get("GEORG_MAP_DIR", "/root/georg_maps"), "Nav_Test.yaml")


class SimCamera(Node):
    """Renders the head camera image from the simulated world."""

    def __init__(self) -> None:
        """Build the MuJoCo world and start the render timer."""
        super().__init__("sim_camera")
        p = self.declare_parameter
        map_file = p("map_file", DEFAULT_MAP).value
        self.width = p("width", 640).value
        self.height = p("height", 360).value
        hfov = math.radians(p("hfov_deg", 69.0).value)  # OAK-D colour camera
        rate = p("rate_hz", 10.0).value  # like the real camera
        self.frame = p("camera_frame", "oak_rgb_camera_optical_frame").value
        self.base_frame = p("base_frame", "base_footprint").value
        self.quality = p("jpeg_quality", 80).value
        # MJCF snippet with the real furniture meshes (pkg_sim/tools/arena_convert.py); the
        # box walls of the map are hidden then. Empty: <map>_visuals.xml next to the map
        visuals = p("visuals_file", "").value or worlds.visuals_for(map_file)
        self.vfov = math.degrees(2 * math.atan(math.tan(hfov / 2) * self.height / self.width))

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
        self.pub = self.create_publisher(
            CompressedImage, "oak/rgb/image_raw/compressed", qos_profile_sensor_data
        )
        self.create_timer(1.0 / rate, self._render)
        self._warned = False
        self.get_logger().info(
            f"sim camera ready: {self.width}x{self.height} @ {rate} Hz, hfov "
            f"{math.degrees(hfov):.0f} deg, frame {self.frame}, map {map_file}"
        )

    def _build(self, map_file: str, visuals: str) -> None:
        """MuJoCo scene and renderer for a map (and its furniture meshes, if any)."""
        world = World.from_yaml(map_file)
        xml = add_visuals(build_mjcf(world, (0.0, 0.0, 0.0), 0.2))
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
        msg = CompressedImage()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame
        msg.format = "jpeg"
        msg.data = buf.getvalue()
        self.pub.publish(msg)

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
