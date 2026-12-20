"""Which scene objects the simulated head camera sees. No ROS in here.

Stand-in for the object detection of the robot: an object is seen when it is within range,
inside the horizontal field of view of the robot's heading and not hidden behind a wall.

- View: field of view, range and occlusion margin of the camera
- visible_objects: the objects seen from a pose, nearest first
"""

import math
from dataclasses import dataclass

from sim_worlds.pose import Pose
from sim_worlds.scene_object import SceneObject
from sim_worlds.world import World


@dataclass(frozen=True)
class View:
    """What the simulated camera can see."""

    hfov_rad: float
    range_m: float
    # objects stand inside their furniture polygon (a bottle on a table): a beam may end this
    # much before the object without hiding it
    occlusion_margin_m: float


def visible_objects(
    objects: list[SceneObject], pose: Pose, world: World, view: View
) -> list[SceneObject]:
    """Returns the objects the camera sees from a robot pose, nearest first.

    Args:
        objects: Candidate objects in the map frame.
        pose: Robot pose in the map frame; the camera looks along its heading.
        world: Walls and furniture that can hide objects.
        view: Field of view, range and occlusion margin.

    Returns:
        The visible objects sorted by distance.
    """
    seen = []
    for obj in objects:
        distance = math.hypot(obj.x - pose.x, obj.y - pose.y)
        bearing = math.atan2(obj.y - pose.y, obj.x - pose.x)
        off_axis = abs(math.remainder(bearing - pose.yaw, math.tau))
        if distance > view.range_m or off_axis > view.hfov_rad / 2:
            continue
        hit = world.raycast((pose.x, pose.y), bearing, distance)
        if hit >= distance - view.occlusion_margin_m:
            seen.append((distance, obj))
    return [obj for _, obj in sorted(seen, key=lambda item: item[0])]
