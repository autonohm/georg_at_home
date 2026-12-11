#!/usr/bin/env python3
"""P2 gate: Georg drives through a room and finds the objects only with the camera.

Runs in the evaluation image with pkg_sim (check_tour) and this package on PYTHONPATH, see
check_camera_perception.bash.
- Survey: Nav2 tour with a pause per waypoint; keeps the image with the most boxes and the costmap
- survey_room: drives the waypoints and reads the object memory
- gate_report: recall and position errors against the true objects of the world file
- main: writes the JSON, a box image per waypoint and p2_costmap.png
"""

import argparse
import json
from pathlib import Path

import numpy as np
import rclpy
import yaml
from check_tour import Tour
from georg_perception_msgs.srv import ListObjects
from nav_msgs.msg import OccupancyGrid
from rclpy.client import Client
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import CompressedImage
from std_srvs.srv import Trigger

from camera_perception.core_eval import Placed, marked_costmap, match, objects_near, png

# THOR category of the world file -> class of our YOLO model
OUR_CLASS = {"apple": "apple", "bowl": "bowl", "cup": "cup", "mug": "cup", "fork": "fork"}
OUR_CLASS |= {"knife": "knife", "butter_knife": "knife", "spoon": "spoon", "dish_sponge": "sponge"}
OUR_CLASS |= {"soap_bar": "soap", "soap_bottle": "soap", "tissue_box": "tissue"}
MATCH_RADIUS_M = 0.3
NEAR_WAYPOINT_M = 2.0  # true objects this close to a waypoint count as "in the room"
MIN_RECALL = 0.5
MAX_MEAN_ERROR_M = 0.15
SERVICE_TIMEOUT_S = 10.0


class Survey(Tour):
    """Tour that also keeps the latest box image and the global costmap."""

    def __init__(self) -> None:
        super().__init__()
        self.image = b""
        self.costmap: OccupancyGrid | None = None
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(
            CompressedImage, "yolo/chest/debug_image/compressed", self.on_image, 10
        )
        self.create_subscription(OccupancyGrid, "global_costmap/costmap", self.on_costmap, latched)
        self.forget = self.create_client(Trigger, "perception/forget")
        self.list_objects = self.create_client(ListObjects, "perception/list_objects")

    def on_image(self, msg: CompressedImage) -> None:
        """Keeps the latest box image.

        Args:
            msg: JPEG with the boxes of yolo_ros.
        """
        self.image = bytes(msg.data)

    def on_costmap(self, msg: OccupancyGrid) -> None:
        """Keeps the latest global costmap.

        Args:
            msg: Global costmap of Nav2.
        """
        self.costmap = msg

    def pause(self, seconds: float) -> None:
        """Spins for some sim seconds so detections can arrive.

        Args:
            seconds: Duration in sim time [s].
        """
        end = self.get_clock().now().nanoseconds * 1e-9 + seconds
        while self.get_clock().now().nanoseconds * 1e-9 < end:
            rclpy.spin_once(self, timeout_sec=0.1)

    def call(self, client: Client, request: object) -> object:
        """Calls a service and waits for the answer.

        Args:
            client: Service client.
            request: Request message.

        Returns:
            The response message.

        Raises:
            RuntimeError: The service is missing or does not answer in time.
        """
        if not client.wait_for_service(timeout_sec=SERVICE_TIMEOUT_S):
            raise RuntimeError(f"service {client.srv_name} not available")
        future = client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=SERVICE_TIMEOUT_S)
        if future.result() is None:
            raise RuntimeError(f"no answer from {client.srv_name}")
        return future.result()


def survey_room(survey: Survey, waypoints: list[tuple], pause_s: float) -> tuple[list, list]:
    """Empties the object memory, drives the waypoints and reads the memory.

    Args:
        survey: The running survey node.
        waypoints: Waypoints x, y, yaw [m, m, rad].
        pause_s: Pause at each waypoint [s].

    Returns:
        The visit results and the objects found (our classes, map frame).
    """
    survey.waitUntilNav2Active(localizer="slam_toolbox")
    survey.call(survey.forget, Trigger.Request())
    visits = []
    for index, goal in enumerate(waypoints):
        visits.append(survey.visit(f"w{index + 1}", goal, 120.0))
        survey.pause(pause_s)
        visits[-1]["boxes_jpg"] = survey.image
    survey.pause(2.0)  # costmap update
    objects = survey.call(survey.list_objects, ListObjects.Request()).objects.detections
    best = [(d.results[0].hypothesis.class_id, d.results[0].pose.pose.position) for d in objects]
    found = [Placed(class_id, p.x, p.y, p.z) for class_id, p in best]
    return visits, found


def gate_report(
    truth: dict[str, Placed], found: list[Placed], visits: list[dict], sources: list
) -> dict:
    """Compares found and true objects and decides the gate.

    Args:
        truth: True objects by name.
        found: Objects of the object memory.
        visits: Results of the waypoint visits.
        sources: Nodes that publish perception/detections; only the camera may.

    Returns:
        Match report with names, missed objects, visits, limits and ok.
    """
    report = match(list(truth.values()), found, MATCH_RADIUS_M)
    names = list(truth)
    for pair in report["matches"]:
        pair["truth"], pair["found"] = names[pair["truth"]], found[pair["found"]].class_id
    report["missed"] = sorted(set(names) - {m["truth"] for m in report["matches"]})
    report["ok"] = (
        all(v["ok"] and v["boxes_jpg"] for v in visits)  # YOLO saw every waypoint
        and sources == ["camera_perception"]  # no ground truth from sim_perception
        and (report["recall"] or 0.0) >= MIN_RECALL
        and report["mean_error_m"] is not None
        and report["mean_error_m"] <= MAX_MEAN_ERROR_M
    )
    report.update(visits=visits, found_objects=[vars(f) for f in found], detection_sources=sources)
    report["limits"] = {"min_recall": MIN_RECALL, "max_mean_error_m": MAX_MEAN_ERROR_M}
    return report


def main() -> None:
    """Runs the survey and writes the gate files.

    Raises:
        SystemExit: 0 if the gate passed, else 1.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("world_file", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("waypoints", nargs="+", help="x,y,yaw in the map frame")
    parser.add_argument("--pause-s", type=float, default=5.0)
    args = parser.parse_args()
    waypoints = [tuple(float(v) for v in w.split(",")) for w in args.waypoints]
    rclpy.init()
    survey = Survey()
    visits, found = survey_room(survey, waypoints, args.pause_s)
    scene = yaml.safe_load(args.world_file.read_text(encoding="utf-8"))["scene_objects"]
    truth = objects_near(scene, OUR_CLASS, waypoints, NEAR_WAYPOINT_M)
    publishers = survey.get_publishers_info_by_topic("perception/detections")
    sources = sorted({info.node_name for info in publishers})
    report = {"world": args.world_file.name, **gate_report(truth, found, visits, sources)}
    out = args.output_dir
    for visit in visits:  # the images go to files, not into the JSON
        out.joinpath(f"p2_boxes_{visit['place']}.jpg").write_bytes(visit.pop("boxes_jpg"))
    out.joinpath("p2_camera_perception.json").write_text(json.dumps(report, indent=2) + "\n")
    if survey.costmap is not None:
        out.joinpath("p2_costmap.png").write_bytes(_costmap_png(survey.costmap, truth, found))
    survey.get_logger().info(json.dumps({k: report[k] for k in ("ok", "recall", "mean_error_m")}))
    survey.destroy_node()
    rclpy.shutdown()
    raise SystemExit(0 if report["ok"] else 1)


def _costmap_png(grid: OccupancyGrid, truth: dict[str, Placed], found: list[Placed]) -> bytes:
    cost = np.array(grid.data, dtype=np.int8).reshape(grid.info.height, grid.info.width)
    origin = (grid.info.origin.position.x, grid.info.origin.position.y)
    marks = [(list(truth.values()), (0, 170, 0)), (found, (230, 0, 0))]  # green true, red found
    return png(marked_costmap(cost, origin, grid.info.resolution, marks))


if __name__ == "__main__":
    main()
