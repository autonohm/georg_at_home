"""Tasks that ask the perception capability what Georg sees (L0 interfaces).

Sim: pkg_sim answers from the objects of the world; robot: pkg_object_detection.

- SeenObject: class and map position of one detection
- Detect: objects in view now, written to state.detections
- Locate: searches one class, written to state.located
- ListObjects: what pkg_object_memory remembers, written to state.remembered
- seen_objects: SeenObject list from a vision_msgs Detection3DArray
"""

from dataclasses import dataclass
from typing import Any

from georg_perception_msgs.action import LocateObject
from georg_perception_msgs.srv import Detect as DetectService
from georg_perception_msgs.srv import ListObjects as ListObjectsService
from rclpy.time import Time

from .base import BaseTask
from .priority import TaskPriority
from .timeout_watcher import wait_for_action_result, wait_for_service_result

DETECT_TIMEOUT_S = 5.0
LOCATE_TIMEOUT_S = 10.0
LOCATE_MARGIN_S = 5.0  # the server stops at timeout_s; the client waits a bit longer
LIST_TIMEOUT_S = 5.0
NS_PER_S = 1e9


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


class Detect(BaseTask):
    """Asks which objects are in view; True if the perception answered."""

    def __init__(self, class_ids: tuple[str, ...] = (), priority: TaskPriority = TaskPriority.LOW):
        """Stores the classes.

        Args:
            class_ids: Only these classes; empty = all.
            priority: What a failure means for the mission.
        """
        super().__init__("Detect", priority)
        self.class_ids = list(class_ids)

    async def run(self, robot: Any, state: Any) -> bool:
        """Calls perception/detect and writes state.detections.

        Args:
            robot: Georg with detect_client.
            state: Mission state; abort_requested stops waiting.

        Returns:
            True if the perception answered (also with nothing in view).
        """
        response = await wait_for_service_result(
            robot.detect_client,
            DetectService.Request(class_ids=self.class_ids),
            timeout=DETECT_TIMEOUT_S,
            abort_check=lambda: state.abort_requested,
        )
        if response is None:
            return False
        state.detections = seen_objects(response.detections)
        return True


class Locate(BaseTask):
    """Searches an object of one class; True if found."""

    def __init__(
        self,
        class_id: str,
        timeout_s: float = LOCATE_TIMEOUT_S,
        priority: TaskPriority = TaskPriority.LOW,
    ):
        """Stores the class.

        Args:
            class_id: Object class to find, e.g. "mug".
            timeout_s: Longest search [s].
            priority: What a failure means for the mission.
        """
        super().__init__(f"Locate({class_id})", priority)
        self.goal = LocateObject.Goal(class_id=class_id, timeout_s=timeout_s)

    async def run(self, robot: Any, state: Any) -> bool:
        """Runs perception/locate_object and writes state.located (None if not found).

        Args:
            robot: Georg with locate_client.
            state: Mission state; abort_requested cancels the search.

        Returns:
            True if the object was found.
        """
        result = await wait_for_action_result(
            robot.locate_client,
            self.goal,
            timeout=self.goal.timeout_s + LOCATE_MARGIN_S,
            abort_check=lambda: state.abort_requested,
        )
        found = result is not None and result.found
        state.located = seen_objects([result.detection])[0] if found else None
        return found


class ListObjects(BaseTask):
    """Asks pkg_object_memory what it remembers; True if it answered."""

    def __init__(self, class_ids: tuple[str, ...] = (), priority: TaskPriority = TaskPriority.LOW):
        """Stores the classes.

        Args:
            class_ids: Only these classes; empty = all.
            priority: What a failure means for the mission.
        """
        super().__init__("ListObjects", priority)
        self.class_ids = list(class_ids)

    async def run(self, robot: Any, state: Any) -> bool:
        """Calls perception/list_objects and writes state.remembered.

        Args:
            robot: Georg with list_objects_client.
            state: Mission state; abort_requested stops waiting.

        Returns:
            True if the memory answered (also when it knows nothing).
        """
        response = await wait_for_service_result(
            robot.list_objects_client,
            ListObjectsService.Request(class_ids=self.class_ids),
            timeout=LIST_TIMEOUT_S,
            abort_check=lambda: state.abort_requested,
        )
        if response is None:
            return False
        state.remembered = seen_objects(response.objects)
        return True


def seen_objects(detections: Any) -> list[SeenObject]:
    """Converts detections to class and map position.

    Args:
        detections: vision_msgs Detection3DArray, or a list of Detection3D.

    Returns:
        One SeenObject per detection with a result, in the given order.
    """
    items = getattr(detections, "detections", detections)
    seen = []
    for detection in items:
        if not detection.results:
            continue
        hypothesis = detection.results[0]
        position = hypothesis.pose.pose.position
        stamp_s = Time.from_msg(detection.header.stamp).nanoseconds / NS_PER_S
        seen.append(SeenObject(hypothesis.hypothesis.class_id, position.x, position.y, stamp_s))
    return seen
