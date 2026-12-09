"""Shared state of a running mission.

- RobotState: what the tasks read and write while a mission runs
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RobotState:
    """State shared by Georg's interfaces and the tasks; tasks may add their own fields."""

    abort_requested: bool = False  # set by cancel_mission and on shutdown
    map_pose: tuple[float, float, float] | None = None  # x, y [m], yaw [deg] in map; None = no SLAM
    current_position: tuple[float, float] | None = None  # x, y [m] in odom
    current_orientation: Any = None  # geometry_msgs/Quaternion in odom
    scene_description: str = ""  # DescribeScene
    scene_sentences: list[str] = field(default_factory=list)  # DescribeScene
    detections: list[Any] = field(default_factory=list)  # Detect: SeenObject list
    located: Any = None  # Locate: SeenObject or None
    refusal: str = ""  # NavigatePlace, LookAround: why L4 refused, empty if approved
    remembered: list[Any] = field(default_factory=list)  # ListObjects: SeenObject list
    turn_started_s: float = 0.0  # LookAround: node clock at the start of the turn [s]
