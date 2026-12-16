#!/usr/bin/env python3
"""Arm capability: is a palm pose reachable, and move a palm there (pib-sdk IK).

- ArmNode: serves arm/check_reach and the action arm/move_to_pose; sends motor targets to
  apply_joint_trajectory (sim: fake motors of pkg_pib_model) and waits for joint_states
- main: starts the node
"""

import math
from pathlib import Path

import rclpy
import yaml
from datatypes.srv import ApplyJointTrajectory
from geometry_msgs.msg import PoseStamped
from georg_arm_msgs.action import MoveArm
from georg_arm_msgs.msg import Reach
from georg_arm_msgs.srv import CheckReach
from pib_sdk.kinematics import ChainKinematics
from pib_sdk.robot_model import get_arm_model
from rclpy.action import ActionServer
from rclpy.action.server import ServerGoalHandle
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from rclpy.task import Future
from rclpy.time import Time
from sensor_msgs.msg import JointState
from tf2_geometry_msgs import do_transform_pose
from tf2_ros import Buffer, TransformException, TransformListener
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

from body_kinematics.core import Motors, bounded_arm, ik_target_mm, solve

NODE_NAME = "arm"
CENTIDEG_PER_RAD = 18000.0 / math.pi  # joint_states of pib-backend are in centidegrees
GUESSES = ("rest", "zero")  # named configurations the solver restarts from


class ArmNode(Node):
    """Answers reach queries and moves one palm at a time."""

    def __init__(self) -> None:
        """Reads the arm parameters and creates the solver, the interfaces and TF."""
        super().__init__(NODE_NAME)
        param = self.declare_parameter
        self.base_frame = param("base_frame", "root").value
        self.offset = tuple(param("ik_base_offset_m", [0.0, 0.0, 0.7731]).value)
        flipped = set(param("flipped_motors", [""]).value)
        limits = yaml.safe_load(Path(param("limits_file", "").value).read_text(encoding="utf-8"))
        self.timeout_s = param("move_timeout_s", 10.0).value
        self.tolerance_rad = param("arrive_tolerance_rad", 0.02).value
        self.arms = {side: _arm(side, flipped, limits) for side in ("left", "right")}
        self.motor_rad: dict[str, float] = {}
        self.arrival: tuple[dict[str, float], Future] | None = None
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.apply = self.create_client(ApplyJointTrajectory, "safety/apply_joint_trajectory")
        self.create_subscription(JointState, "joint_states", self.on_joint_states, 10)
        self.reach_service = self.create_service(CheckReach, "arm/check_reach", self.on_check)
        self.move_server = ActionServer(self, MoveArm, "arm/move_to_pose", self.on_move)

    def on_joint_states(self, msg: JointState) -> None:
        """Keeps the motor angles and ends a move whose motors have arrived.

        Args:
            msg: Motor positions of pib-backend in centidegrees.
        """
        for name, centideg in zip(msg.name, msg.position):
            self.motor_rad[name] = centideg / CENTIDEG_PER_RAD
        if self.arrival is not None and self._error(self.arrival[0]) <= self.tolerance_rad:
            _resolve(self.arrival[1], True)

    def on_check(self, request: CheckReach.Request, response: CheckReach.Response):
        """Tells whether a palm pose is reachable and why not.

        Args:
            request: Arm side, target pose and whether the orientation counts.
            response: Response to fill.

        Returns:
            The reach answer with motor angles if reachable.
        """
        response.reach = self._reach(request.arm, request.target, request.use_orientation)
        return response

    async def on_move(self, goal_handle: ServerGoalHandle) -> MoveArm.Result:
        """Moves the palm if the target is reachable, else rejects it with the reason.

        Args:
            goal_handle: Goal with arm side, target pose and use_orientation.

        Returns:
            Reach answer, success and the largest remaining motor error.
        """
        goal = goal_handle.request
        reach = self._reach(goal.arm, goal.target, goal.use_orientation)
        if reach.code != Reach.REACHABLE:
            goal_handle.abort()
            return MoveArm.Result(reach=reach, message=reach.message)
        targets = dict(zip(reach.motor_names, reach.motor_positions))
        goal_handle.publish_feedback(MoveArm.Feedback(state="moving"))
        sent = await self.apply.call_async(_trajectory(targets))
        arrived = sent.successful and await self._arrival(targets)
        error = self._error(targets)
        message = "arrived" if arrived else "motors did not arrive in time or were refused"
        (goal_handle.succeed if arrived else goal_handle.abort)()
        return MoveArm.Result(
            reach=reach, success=arrived, max_motor_error_rad=error, message=message
        )

    def hold(self) -> None:
        """Stops a running move: the motors get their current angles as target (on shutdown)."""
        if self.arrival is None:
            return
        here = {n: self.motor_rad[n] for n in self.arrival[0] if n in self.motor_rad}
        rclpy.spin_until_future_complete(self, self.apply.call_async(_trajectory(here)), None, 1.0)

    def _reach(self, side: str, target: PoseStamped, use_orientation: bool) -> Reach:
        if side not in self.arms:
            return Reach(code=Reach.NO_SOLUTION, message=f"unknown arm {side!r}")
        try:
            transform = self.tf_buffer.lookup_transform(
                self.base_frame, target.header.frame_id, Time()
            )
        except TransformException as error:
            return Reach(code=Reach.NO_TRANSFORM, message=str(error))
        pose = do_transform_pose(target.pose, transform)
        xyz = ik_target_mm((pose.position.x, pose.position.y, pose.position.z), self.offset)
        rpy = _rpy(pose.orientation) if use_orientation else None
        kinematics, motors = self.arms[side]
        guesses = [list(kinematics.named_configuration(name)) for name in GUESSES]
        solution = solve(kinematics, (xyz, rpy), motors, guesses)
        return Reach(
            code=int(solution.code),
            message=solution.message,
            motor_names=list(motors.names),
            motor_positions=list(solution.motor_positions),
        )

    async def _arrival(self, targets: dict[str, float]) -> bool:
        done = Future()
        self.arrival = (targets, done)
        timer = self.create_timer(self.timeout_s, lambda: _resolve(done, False))
        arrived = await done
        self.destroy_timer(timer)
        self.arrival = None
        return arrived

    def _error(self, targets: dict[str, float]) -> float:
        return max(abs(self.motor_rad.get(n, math.inf) - v) for n, v in targets.items())


def _arm(side: str, flipped: set[str], limits: dict) -> tuple[ChainKinematics, Motors]:
    names = tuple(get_arm_model(side).motor_names)
    default = (limits["default_min"], limits["default_max"])
    motors = Motors(
        names=names,
        limits=tuple(tuple(limits.get("motors", {}).get(n, default)) for n in names),
        signs=tuple(-1.0 if n in flipped else 1.0 for n in names),
    )
    return bounded_arm(side, motors), motors


def _trajectory(targets: dict[str, float]) -> ApplyJointTrajectory.Request:
    point = JointTrajectoryPoint(positions=list(targets.values()))
    return ApplyJointTrajectory.Request(
        joint_trajectory=JointTrajectory(joint_names=list(targets), points=[point])
    )


def _rpy(q) -> tuple[float, float, float]:
    roll = math.atan2(2 * (q.w * q.x + q.y * q.z), 1 - 2 * (q.x * q.x + q.y * q.y))
    pitch = math.asin(max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x))))
    yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
    return (roll, pitch, yaw)


def _resolve(future: Future, value: bool) -> None:
    if not future.done():
        future.set_result(value)


def main() -> None:
    """Runs the arm node; on Ctrl+C or docker stop (SIGINT) a running move is stopped first."""
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)  # no context manager in Jazzy
    node = ArmNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.hold()
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
