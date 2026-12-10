#!/usr/bin/env python3
"""Copies a recording without what the live stack of the replay publishes again.

The live SLAM builds /map and map -> odom anew, so they are removed; everything else in
keep_topics (raw sensors and recorded decisions for viewing) is copied unchanged.

- filter_bag: copies the kept topics, /tf without map transforms
- main: command line, ros2 run replay raw_only <in> <out>
"""

import argparse
from pathlib import Path

import rosbag2_py
import yaml
from ament_index_python.packages import get_package_share_directory
from rclpy.serialization import deserialize_message, serialize_message
from tf2_msgs.msg import TFMessage

from .core import keep_topic, strip_frames

STORAGE = "mcap"
TF_TOPIC = "/tf"


def filter_bag(src: str, dst: str, keep: list[str], drop_frames: list[str]) -> dict[str, int]:
    """Copies the kept topics of a recording.

    Args:
        src: Recording folder or .mcap file.
        dst: Folder of the new recording; must not exist.
        keep: Topics to copy.
        drop_frames: Frames whose transforms are removed from /tf, e.g. ["map"].

    Returns:
        Copied messages per topic.
    """
    reader = rosbag2_py.SequentialReader()
    reader.open(
        rosbag2_py.StorageOptions(uri=src, storage_id=STORAGE),
        rosbag2_py.ConverterOptions("cdr", "cdr"),
    )
    writer = rosbag2_py.SequentialWriter()
    writer.open(
        rosbag2_py.StorageOptions(uri=dst, storage_id=STORAGE),
        rosbag2_py.ConverterOptions("cdr", "cdr"),
    )
    counts = {}
    for topic in reader.get_all_topics_and_types():
        if keep_topic(topic.name, keep):
            writer.create_topic(topic)
            counts[topic.name] = 0
    while reader.has_next():
        name, data, stamp = reader.read_next()
        if name not in counts:
            continue
        if name == TF_TOPIC:
            data = _without_frames(data, drop_frames)
            if data is None:
                continue
        writer.write(name, data, stamp)
        counts[name] += 1
    del writer  # closes the file
    return counts


def main() -> None:
    """Filters a recording; see --help."""
    params_file = Path(get_package_share_directory("replay")) / "config/params.yaml"
    with open(params_file, encoding="utf-8") as file:
        params = yaml.safe_load(file)["raw_only"]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("src", help="recording folder or .mcap file")
    parser.add_argument("dst", help="folder of the filtered recording (must not exist)")
    args = parser.parse_args()
    counts = filter_bag(args.src, args.dst, params["keep_topics"], params["drop_frames"])
    for name, count in sorted(counts.items()):
        print(f"{count:7d}  {name}")


def _without_frames(data: bytes, drop_frames: list[str]) -> bytes | None:
    message = deserialize_message(data, TFMessage)
    kept = strip_frames(message.transforms, drop_frames)
    if len(kept) == len(message.transforms):
        return data
    if not kept:
        return None
    message.transforms = kept
    return serialize_message(message)


if __name__ == "__main__":
    main()
