#!/usr/bin/env python3
"""P3 gate: palm targets for both arms; reachable ones must be reached, the others rejected.

Palm pose from TF (pib-3d URDF): checks IK, motor signs and base offset together (fake motors).

- ArmCheck: node with the arm/check_reach and arm/move_to_pose clients, TF and motor angles
- main: runs the targets of check_arm_targets.yaml and writes p3_arm.json (see render_arm.py)
"""

import json
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pinocchio as pin
import rclpy
import yaml
from geometry_msgs.msg import PoseStamped, Quaternion
from georg_arm_msgs.action import MoveArm
from georg_arm_msgs.msg import Reach
from georg_arm_msgs.srv import CheckReach
from rclpy.action import ActionClient
from rclpy.node import Node
from rclpy.time import Time
from sensor_msgs.msg import JointState
from tf2_geometry_msgs import do_transform_pose
from tf2_ros import Buffer, TransformListener

URDF = "/ws/model/pib.urdf"
BASE = "root"
PALMS = {"right": "d01_r_palm_right", "left": "d01_l_palm_left"}
ANSWERS = ("REACHABLE", "TOO_FAR", "JOINT_LIMIT", "BEHIND_BODY", "NO_SOLUTION", "NO_TRANSFORM")
CODES = {getattr(Reach, name): name for name in ANSWERS}
MAX_POSITION_ERROR_M = 0.01
MAX_ANGLE_ERROR_RAD = 0.05
MAX_MOTOR_CHANGE_RAD = 0.01  # a rejected goal must not move any motor
STILL_MESSAGES = 5  # joint_states in a row without motion: the arm stands (fake motors 10 Hz)
CENTIDEG_PER_RAD = 18000.0 / math.pi


class ArmCheck(Node):
    """Sends the targets and measures where the palm ends up."""

    def __init__(self) -> None:
        """Creates the clients, the TF listener and the motor angle subscription."""
        super().__init__("arm_check")
        self.motor_rad: dict[str, float] = {}
        self.still = 0  # joint_states in a row in which no motor moved
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.reach_client = self.create_client(CheckReach, "arm/check_reach")
        self.move_client = ActionClient(self, MoveArm, "arm/move_to_pose")
        self.create_subscription(JointState, "joint_states", self.on_joint_states, 10)

    def on_joint_states(self, msg: JointState) -> None:
        """Keeps the motor angles.

        Args:
            msg: Motor positions in centidegrees (pib-backend convention).
        """
        angles = {n: c / CENTIDEG_PER_RAD for n, c in zip(msg.name, msg.position)}
        moved = any(abs(a - self.motor_rad.get(n, a)) > 1e-4 for n, a in angles.items())
        self.still = 0 if moved else self.still + 1
        self.motor_rad.update(angles)

    def ready(self, timeout_s: float) -> bool:
        """Waits for the arm node, the motor angles and TF of both palms.

        Args:
            timeout_s: Longest wait [s].

        Returns:
            True if everything is there.
        """
        found = self.reach_client.wait_for_service(timeout_sec=timeout_s)
        found = found and self.move_client.wait_for_server(timeout_sec=timeout_s)
        for _ in range(int(timeout_s * 10)):
            rclpy.spin_once(self, timeout_sec=0.1)
            if all(self.tf_buffer.can_transform(BASE, p, Time()) for p in PALMS.values()):
                return found and bool(self.motor_rad)
        return False

    def run(self, target: dict) -> dict:
        """Asks check_reach, sends move_to_pose and compares the outcome with the expectation.

        Args:
            target: One entry of check_arm_targets.yaml.

        Returns:
            The target with the answers, the errors and whether it passed.
        """
        pose = _pose(target["frame"], target["xyz"], target.get("rpy"))
        ask = {"arm": target["arm"], "target": pose, "use_orientation": "rpy" in target}
        start = self.get_clock().now()
        reach = self._wait(self.reach_client.call_async(CheckReach.Request(**ask)), 10.0).reach
        query_ms = (self.get_clock().now() - start).nanoseconds * 1e-6
        before = dict(self.motor_rad)
        handle = self._wait(self.move_client.send_goal_async(MoveArm.Goal(**ask)), 10.0)
        result = self._wait(handle.get_result_async(), 30.0).result
        self._settle(10.0)  # "arrived" comes within 0.02 rad per motor; measure the arm at rest
        entry = dict(
            target,
            check_reach=CODES[reach.code],
            check_reach_message=reach.message,
            check_reach_ms=round(query_ms, 1),
            move_answer=CODES[result.reach.code],
            move_success=result.success,
            move_message=result.message,
            chains=self._chains(),
        )
        if target["expect"] == "REACHABLE":
            entry.update(self._palm_error(target["arm"], pose, "rpy" in target))
            ok = result.success and entry["position_error_m"] <= MAX_POSITION_ERROR_M
            ok = ok and entry.get("angle_error_rad", 0.0) <= MAX_ANGLE_ERROR_RAD
        else:
            moved = max(abs(self.motor_rad[n] - v) for n, v in before.items())
            entry["max_motor_change_rad"] = round(moved, 4)
            ok = not result.success and moved <= MAX_MOTOR_CHANGE_RAD
        entry["ok"] = bool(ok and target["expect"] == entry["check_reach"] == entry["move_answer"])
        return entry

    def _palm_error(self, arm: str, target: PoseStamped, use_orientation: bool) -> dict:
        wanted = do_transform_pose(target.pose, self._lookup(target.header.frame_id))
        palm = self._lookup(PALMS[arm]).transform
        gap = [getattr(palm.translation, a) - getattr(wanted.position, a) for a in "xyz"]
        errors = {"target_in_root": [round(getattr(wanted.position, a), 4) for a in "xyz"]}
        errors["position_error_m"] = round(math.dist(gap, (0, 0, 0)), 4)
        if use_orientation:
            dot = sum(getattr(palm.rotation, a) * getattr(wanted.orientation, a) for a in "xyzw")
            errors["angle_error_rad"] = round(2 * math.acos(min(1.0, abs(dot))), 4)
        return errors

    def _chains(self) -> dict[str, list[list[float]]]:
        urdf = Path(URDF).read_text(encoding="utf-8")
        chains = {}
        for arm, palm in PALMS.items():
            moves = [self._lookup(link).transform.translation for link in _chain_links(urdf, palm)]
            chains[arm] = [[round(getattr(m, a), 4) for a in "xyz"] for m in moves]
        return chains

    def _lookup(self, frame: str):
        return self.tf_buffer.lookup_transform(BASE, frame, Time())

    def _settle(self, timeout_s: float) -> None:
        self.still = 0
        for _ in range(int(timeout_s * 20)):
            rclpy.spin_once(self, timeout_sec=0.05)
            if self.still >= STILL_MESSAGES:
                return

    def _wait(self, future, timeout_s: float):
        rclpy.spin_until_future_complete(self, future, timeout_sec=timeout_s)
        return future.result()


def _pose(frame: str, xyz: list[float], rpy: list[float] | None) -> PoseStamped:
    pose = PoseStamped()
    pose.header.frame_id = frame
    pose.pose.position.x, pose.pose.position.y, pose.pose.position.z = xyz
    turn = pin.Quaternion(pin.rpy.rpyToMatrix(*(rpy or (0.0, 0.0, 0.0))))
    pose.pose.orientation = Quaternion(x=turn.x, y=turn.y, z=turn.z, w=turn.w)
    return pose


def _chain_links(urdf: str, tip: str) -> list[str]:
    parent = {
        j.find("child").get("link"): j.find("parent").get("link")
        for j in ET.fromstring(urdf).iter("joint")
    }
    links = [tip]
    while links[-1] != BASE:
        links.append(parent[links[-1]])
    return links[::-1]


def main() -> None:
    """Runs all targets and writes the report; exit code 1 if one target failed."""
    out = Path(sys.argv[1])
    targets = yaml.safe_load(Path(__file__).with_name("check_arm_targets.yaml").read_text())
    rclpy.init()  # no context manager in Jazzy
    check = ArmCheck()
    if not check.ready(120.0):
        raise SystemExit("arm node, motors or palm TF missing")
    entries = [check.run(target) for target in targets]
    check.destroy_node()
    rclpy.try_shutdown()
    report = {
        "ok": all(e["ok"] for e in entries),
        "max_position_error_m": MAX_POSITION_ERROR_M,
        "max_angle_error_rad": MAX_ANGLE_ERROR_RAD,
        "max_motor_change_rad": MAX_MOTOR_CHANGE_RAD,
        "targets": entries,
    }
    (out / "p3_arm.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
