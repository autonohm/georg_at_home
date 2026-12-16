"""What Georg sees and remembers, asked directly by the agent (perception interfaces).

Sim: pkg_sim answers from the objects of the world; robot: pkg_object_detection.

- SeenObject: class and map position of one detection
- Perception: detect, locate and list_objects as awaitable calls
- seen_objects: SeenObject list from vision_msgs Detection3D messages
"""

from dataclasses import dataclass
from typing import Callable

from georg_perception_msgs.action import LocateObject
from georg_perception_msgs.srv import Detect, ListObjects
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.time import Time

from .ros_calls import wait_for_action_result, wait_for_service_result

QUERY_TIMEOUT_S = 5.0
LOCATE_S = 10.0  # the server searches this long; the client waits 5 s more


@dataclass(frozen=True)
class SeenObject:
    """One detected object.

    Attributes:
        class_id: Object class, e.g. "bottle".
        x: Position along x of the map frame [m].
        y: Position along y of the map frame [m].
        stamp_s: When it was seen [s], from the detection header.
    """

    class_id: str
    x: float
    y: float
    stamp_s: float = 0.0


class Perception:
    """Clients of the perception; every call returns None on failure or abort."""

    def __init__(self, node: Node, aborted: Callable[[], bool]) -> None:
        """Creates the clients.

        Args:
            node: Task manager node that owns them.
            aborted: Returns True when the run is cancelled.
        """
        self.aborted = aborted
        self.detect_client = node.create_client(Detect, "perception/detect")
        self.locate_client = ActionClient(node, LocateObject, "perception/locate_object")
        self.list_client = node.create_client(ListObjects, "perception/list_objects")

    async def detect(self) -> list[SeenObject] | None:
        """Asks what is in view now.

        Returns:
            The objects; None if the perception did not answer.
        """
        response = await wait_for_service_result(
            self.detect_client, Detect.Request(), QUERY_TIMEOUT_S, self.aborted
        )
        return None if response is None else seen_objects(response.detections.detections)

    async def locate(self, class_id: str) -> SeenObject | None:
        """Searches one object class in view.

        Args:
            class_id: Object class, e.g. "bottle".

        Returns:
            The object; None if not found.
        """
        goal = LocateObject.Goal(class_id=class_id, timeout_s=LOCATE_S)
        result = await wait_for_action_result(
            self.locate_client, goal, LOCATE_S + 5.0, self.aborted
        )
        if result is None or not result.found:
            return None
        return seen_objects([result.detection])[0]

    async def list_objects(self, class_ids: tuple[str, ...] = ()) -> list[SeenObject] | None:
        """Asks pkg_object_memory what it remembers.

        Args:
            class_ids: Only these classes; empty = all.

        Returns:
            The objects; None if it did not answer.
        """
        request = ListObjects.Request(class_ids=list(class_ids))
        response = await wait_for_service_result(
            self.list_client, request, QUERY_TIMEOUT_S, self.aborted
        )
        return None if response is None else seen_objects(response.objects.detections)


def seen_objects(detections: list) -> list[SeenObject]:
    """Converts vision_msgs Detection3D messages to class and map position.

    Args:
        detections: Detection3D messages.

    Returns:
        One SeenObject per detection with a result, in the given order.
    """
    seen = []
    for detection in detections:
        if not detection.results:
            continue
        hypothesis = detection.results[0]
        position = hypothesis.pose.pose.position
        stamp_s = Time.from_msg(detection.header.stamp).nanoseconds * 1e-9
        seen.append(SeenObject(hypothesis.hypothesis.class_id, position.x, position.y, stamp_s))
    return seen
