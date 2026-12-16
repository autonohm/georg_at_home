"""Service places/get_pose: where Georg drives for a named place (used by the DriveTo block).

- PlacePose: answers GetPlacePose from the known places and Georg's map pose
"""

from georg_task_manager_msgs.srv import GetPlacePose
from rclpy.node import Node

from .core_places import Known, place_goal
from .georg import RobotState
from .georg_pose import pose_stamped


class PlacePose:
    """Serves the goal and the turn for a place of the configured world."""

    def __init__(self, node: Node, known: Known, state: RobotState) -> None:
        """Creates the service.

        Args:
            node: Task manager node that owns the service.
            known: Places and what to face there.
            state: Run state with Georg's map pose.
        """
        self.node = node
        self.known = known
        self.state = state
        node.create_service(GetPlacePose, "places/get_pose", self.on_get_pose)

    def on_get_pose(
        self, request: GetPlacePose.Request, response: GetPlacePose.Response
    ) -> GetPlacePose.Response:
        """Looks up the place.

        Args:
            request: Name of the place, e.g. "Esstisch".
            response: Response to fill.

        Returns:
            found, the goal in map and the turn after arrival, or the reason.
        """
        position = self.known.places.get(request.place)
        if position is None:
            response.reason = f"unknown place {request.place!r}, known: {sorted(self.known.places)}"
            return response
        goal, response.turn_rad = place_goal(
            self.state.map_pose, position, self.known.look_at.get(request.place)
        )
        response.goal = pose_stamped(*goal)
        response.goal.header.stamp = self.node.get_clock().now().to_msg()
        response.found = True
        return response
