#!/usr/bin/env python3
"""Keeps the objects of the simulated world, changeable while the sim runs.

- SimObjects: serves sim/set_object, publishes all objects latched on sim/objects
  (read by the simulated perception and the camera)
- answer_set_object: carries out a sim/set_object request (also for the MuJoCo engine)
- main: starts the node
"""

from collections.abc import Callable
from pathlib import Path

import yaml
from georg_sim_msgs.srv import SetObject
from rclpy.impl.rcutils_logger import RcutilsLogger
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String
from vision_msgs.msg import Detection3DArray

from sim_engine_mujoco.objects import ObjectRequest, furniture, place_object
from sim_worlds import worlds
from sim_worlds.node import run_node
from sim_worlds.object_msgs import to_detections
from sim_worlds.scene_object import scene_objects

NODE_NAME = "sim_objects"
FRAME = "map"


class SimObjects(Node):
    """Holds the objects of the current world and changes them on request."""

    def __init__(self) -> None:
        """Loads the world's objects and creates the interfaces."""
        super().__init__(NODE_NAME)
        self.path = Path(self.declare_parameter("map_file", "/root/georg_maps/Arena.yaml").value)
        self.maps_dir = self.declare_parameter("maps_dir", "/root/georg_maps").value
        self.objects, self.tops = _load(self.path)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.objects_pub = self.create_publisher(Detection3DArray, "sim/objects", latched)
        self.create_subscription(String, "sim/world", self.on_world, latched)
        self.create_service(SetObject, "sim/set_object", self.on_set_object)
        self._publish()

    def on_world(self, msg: String) -> None:
        """Loads the objects of the world the simulator switched to; added ones are gone.

        Args:
            msg: File name of the current world.
        """
        path = worlds.resolve(msg.data, self.maps_dir)
        if path is None or Path(path) == self.path:
            return
        self.path = Path(path)
        self.objects, self.tops = _load(self.path)
        self._publish()

    def on_set_object(
        self, request: SetObject.Request, response: SetObject.Response
    ) -> SetObject.Response:
        """Puts, moves or removes one object.

        Args:
            request: Name, class (empty removes), furniture and position.
            response: Response to fill.

        Returns:
            success, or the reason it was refused.
        """
        return answer_set_object(request, response, self._apply, self.get_logger())

    def _apply(self, wanted: ObjectRequest) -> None:
        self.objects = place_object(self.objects, wanted, self.tops)
        self._publish()

    def _publish(self) -> None:
        stamp = self.get_clock().now().to_msg()
        self.objects_pub.publish(to_detections(self.objects, FRAME, stamp))


def answer_set_object(
    request: SetObject.Request,
    response: SetObject.Response,
    apply: Callable[[ObjectRequest], None],
    logger: RcutilsLogger,
) -> SetObject.Response:
    """Carry out a sim/set_object request, shared by the object keepers of all engines.

    Args:
        request: Name, class (empty removes), furniture and position.
        response: Response to fill.
        apply: Changes the objects; raises ValueError to refuse.
        logger: Logs what happened.
    Returns:
        success, or the reason it was refused.
    """
    p = request.position
    try:
        apply(ObjectRequest(request.name, request.class_id, request.on, p.x, p.y, p.z))
    except ValueError as refused:  # outside input
        response.message = str(refused)
        logger.warn(f"set_object refused: {refused}")
        return response
    response.success = True
    response.message = "removed" if not request.class_id else "placed"
    logger.info(f"{request.name}: {response.message}")
    return response


def _load(path: Path) -> tuple[list, dict]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return scene_objects(data), furniture(data)


def main() -> None:
    """Runs the object keeper until shutdown."""
    run_node(SimObjects)


if __name__ == "__main__":
    main()
