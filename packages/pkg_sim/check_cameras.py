#!/usr/bin/env python3
"""Check that lidar and cameras deliver data, and save one picture of every camera (P1 gate).

- Sensors: counts messages per topic for a while and writes rates as JSON
- save_pictures: head and chest colour image as JPEG, chest depth as a false-colour PNG
"""

import argparse
import io
import json
from collections.abc import Callable
from pathlib import Path

import numpy as np
import rclpy
from PIL import Image as PilImage
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo, CompressedImage, Image, LaserScan

TOPICS = {
    "merged_scan": LaserScan,
    "oak/rgb/image_raw/compressed": CompressedImage,
    "chest_camera/color/image_raw/compressed": CompressedImage,
    "chest_camera/color/camera_info": CameraInfo,
    "chest_camera/depth/image_raw": Image,
}
PICTURES = {
    "oak/rgb/image_raw/compressed": "head.jpg",
    "chest_camera/color/image_raw/compressed": "chest_color.jpg",
    "chest_camera/depth/image_raw": "chest_depth.png",
}
MIN_RATE_HZ = 2.0


class Sensors(Node):
    """Counts messages of the sensor topics and keeps the last one."""

    def __init__(self) -> None:
        super().__init__("check_cameras")
        self.counts = dict.fromkeys(TOPICS, 0)
        self.last: dict = {}
        for topic, kind in TOPICS.items():
            self.create_subscription(
                kind, topic, lambda msg, t=topic: self.on_message(t, msg), qos_profile_sensor_data
            )

    def on_message(self, topic: str, msg: object) -> None:
        """Count a message and keep it.

        Args:
            topic: Topic name.
            msg: Received message.
        """
        self.counts[topic] += 1
        self.last[topic] = msg


def depth_picture(msg: Image) -> PilImage.Image:
    """False-colour picture of a 16UC1 depth image: near red, far blue, invalid black.

    Args:
        msg: Depth image in millimetres.
    Returns:
        RGB picture.
    """
    depth = np.frombuffer(bytes(msg.data), dtype="<u2").reshape(msg.height, msg.width)
    scale = np.clip(depth / max(1, int(depth.max())), 0, 1)
    rgb = np.stack([1 - scale, 1 - np.abs(scale - 0.5) * 2, scale], axis=-1) * 255
    rgb[depth == 0] = 0
    return PilImage.fromarray(rgb.astype(np.uint8))


def save_pictures(last: dict, folder: Path, prefix: str) -> list[str]:
    """Write one picture per camera topic that delivered a message.

    Args:
        last: Last message per topic.
        folder: Output folder.
        prefix: File name prefix, e.g. the world name.
    Returns:
        Written file names.
    """
    written = []
    for topic, name in PICTURES.items():
        msg = last.get(topic)
        if msg is None:
            continue
        if isinstance(msg, CompressedImage):
            picture = PilImage.open(io.BytesIO(bytes(msg.data)))
        else:
            picture = depth_picture(msg)
        picture.save(folder / f"{prefix}_{name}")
        written.append(f"{prefix}_{name}")
    return written


def spin_for(node: Node, seconds: float, done: Callable[[], bool]) -> None:
    """Spin until a condition holds or the time is up.

    Args:
        node: Node to spin.
        seconds: Longest wait in seconds (wall clock).
        done: Condition that ends the wait early.
    """
    end = node.get_clock().now().nanoseconds + seconds * 1e9
    while node.get_clock().now().nanoseconds < end and not done():
        rclpy.spin_once(node, timeout_sec=0.1)


def main() -> None:
    """Listen, save pictures and write the JSON; exit code 1 if a sensor is too slow."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("prefix")
    parser.add_argument("--duration-s", type=float, default=20.0)
    parser.add_argument("--startup-timeout-s", type=float, default=120.0)
    args = parser.parse_args()
    rclpy.init()
    node = Sensors()
    spin_for(node, args.startup_timeout_s, lambda: len(node.last) == len(TOPICS))
    node.counts = dict.fromkeys(TOPICS, 0)  # measure only after every sensor is up
    spin_for(node, args.duration_s, lambda: False)
    rates = {t: round(n / args.duration_s, 2) for t, n in node.counts.items()}
    report = {
        "prefix": args.prefix,
        "rates_hz": rates,
        "pictures": save_pictures(node.last, args.folder, args.prefix),
        "ok": all(r >= MIN_RATE_HZ for r in rates.values()),
    }
    (args.folder / f"{args.prefix}_sensors.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    node.destroy_node()
    rclpy.shutdown()
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
