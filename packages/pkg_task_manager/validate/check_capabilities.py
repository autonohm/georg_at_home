#!/usr/bin/env python3
"""Probe for the P4 gate: every capability action once in the simulation, cancel included.

- Probe: navigator node with clients for speech, poses and perception
- run_goal: sends an action goal, optionally cancels it, returns status and result
- CHECKS: the checks in order; each returns (ok, detail)
- main: runs all checks and writes p4_capabilities.json, exit code 1 if one failed
"""

import json
import math
import sys
import time
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped
from georg_gesture_msgs.action import PibFaceFollowInterface, PibPose
from georg_perception_msgs.action import LocateObject
from georg_perception_msgs.srv import Detect
from georg_speech_msgs.action import Listen, Speak
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from rclpy.action import ActionClient

SERVER_WAIT_S = 30.0
SCRIPTED_REPLY = "Bring mir bitte die Flasche vom Esstisch"  # fake_pib_backend listen_replies[0]
TARGET = ("mug", "Tasse_Esstisch", 2.04, 2.45)  # class, id, x, y in map
# turn on the spot at the sim start to face the cup: Nav2 stops within its yaw tolerance
# (0.25 rad), the camera sees ±0.6 rad (the narrow approach is N2, P9)
VIEW_POSE = (3.2, 3.65, math.atan2(TARGET[3] - 3.65, TARGET[2] - 3.2))
POSITION_TOLERANCE_M = 0.01
CANCEL_AFTER_S = 1.0
STATUS = {GoalStatus.STATUS_SUCCEEDED: "SUCCEEDED", GoalStatus.STATUS_CANCELED: "CANCELED",
          GoalStatus.STATUS_ABORTED: "ABORTED"}  # fmt: skip


class Probe(BasicNavigator):
    """Navigator with the clients of all capabilities."""

    def __init__(self) -> None:
        """Creates the action and service clients."""
        super().__init__("capability_probe")
        self.speak = ActionClient(self, Speak, "speech/speak")
        self.listen = ActionClient(self, Listen, "audio/listen")
        self.pose = ActionClient(self, PibPose, "pib/pose")
        self.face_follow = ActionClient(self, PibFaceFollowInterface, "face_follow_interface")
        self.locate = ActionClient(self, LocateObject, "perception/locate_object")
        self.detect = self.create_client(Detect, "perception/detect")


def run_goal(node: Probe, client: ActionClient, goal: object, cancel_after_s: float = 0.0) -> tuple:
    """Sends a goal and waits for its end.

    Args:
        node: Node that spins the futures.
        client: Action client of the capability.
        goal: Goal message.
        cancel_after_s: Cancel the goal after this many seconds; 0 = never.

    Returns:
        (status name, result message or None); status REJECTED or NO_SERVER otherwise.
    """
    if not client.wait_for_server(timeout_sec=SERVER_WAIT_S):
        return "NO_SERVER", None
    sent = client.send_goal_async(goal)
    rclpy.spin_until_future_complete(node, sent)
    handle = sent.result()
    if not handle.accepted:
        return "REJECTED", None
    done = handle.get_result_async()
    if cancel_after_s:
        rclpy.spin_until_future_complete(node, done, timeout_sec=cancel_after_s)
        handle.cancel_goal_async()
    rclpy.spin_until_future_complete(node, done)
    response = done.result()
    return STATUS.get(response.status, str(response.status)), response.result


def detect(node: Probe, class_ids: list[str]) -> list[str]:
    """Calls perception/detect and returns the detected object ids.

    Args:
        node: Node that spins the future.
        class_ids: Classes to keep; empty = all.

    Returns:
        Ids of the detections, nearest first.
    """
    node.detect.wait_for_service(timeout_sec=SERVER_WAIT_S)
    future = node.detect.call_async(Detect.Request(class_ids=class_ids))
    rclpy.spin_until_future_complete(node, future)
    return [d.id for d in future.result().detections.detections]


def _check_speak(node: Probe) -> tuple[bool, str]:
    status, result = run_goal(node, node.speak, Speak.Goal(text="Hallo, ich bin Georg"))
    return status == "SUCCEEDED" and result.success, f"{status} {result and result.message}"


def _check_listen(node: Probe) -> tuple[bool, str]:
    status, result = run_goal(node, node.listen, Listen.Goal(mode=Listen.Goal.MODE_SPEECH))
    heard = result.transcript if result else None
    return status == "SUCCEEDED" and heard == SCRIPTED_REPLY, f"{status} {heard!r}"


def _check_listen_cancel(node: Probe) -> tuple[bool, str]:
    goal = Listen.Goal(mode=Listen.Goal.MODE_DOORBELL, timeout_sec=30.0)
    start = time.monotonic()
    status, _ = run_goal(node, node.listen, goal, cancel_after_s=CANCEL_AFTER_S)
    took = time.monotonic() - start
    return status == "CANCELED" and took < CANCEL_AFTER_S + 1.0, f"{status} after {took:.2f} s"


def _check_pose(node: Probe) -> tuple[bool, str]:
    status, result = run_goal(node, node.pose, PibPose.Goal(pose="umschauen"))
    return status == "SUCCEEDED", f"{status} {result and result.message}"


def _check_pose_cancel(node: Probe) -> tuple[bool, str]:
    status, _ = run_goal(
        node, node.pose, PibPose.Goal(pose="winken"), cancel_after_s=CANCEL_AFTER_S
    )
    return status == "CANCELED", status


def _check_face_follow_cancel(node: Probe) -> tuple[bool, str]:
    goal = PibFaceFollowInterface.Goal(use_yunet=False)
    status, _ = run_goal(node, node.face_follow, goal, cancel_after_s=CANCEL_AFTER_S)
    return status == "CANCELED", status


def _check_drive_to_view(node: Probe) -> tuple[bool, str]:
    target = PoseStamped()
    target.header.frame_id = "map"
    target.pose.position.x, target.pose.position.y = VIEW_POSE[:2]
    target.pose.orientation.z = math.sin(VIEW_POSE[2] / 2)
    target.pose.orientation.w = math.cos(VIEW_POSE[2] / 2)
    node.goToPose(target)
    while not node.isTaskComplete():
        time.sleep(0.1)
    result = node.getResult()
    return result == TaskResult.SUCCEEDED, str(result)


def _check_detect(node: Probe) -> tuple[bool, str]:
    seen, mugs, unicorns = detect(node, []), detect(node, [TARGET[0]]), detect(node, ["unicorn"])
    ok = mugs == [TARGET[1]] and TARGET[1] in seen and not unicorns
    return ok, f"all {seen}, {TARGET[0]} {mugs}, unicorn {unicorns}"


def _check_locate(node: Probe) -> tuple[bool, str]:
    status, result = run_goal(
        node, node.locate, LocateObject.Goal(class_id=TARGET[0], timeout_s=5.0)
    )
    if status != "SUCCEEDED" or not result.found:
        return False, f"{status} {result and result.message}"
    where = result.detection.results[0].pose.pose.position
    error = math.hypot(where.x - TARGET[2], where.y - TARGET[3])
    ok = result.detection.id == TARGET[1] and error < POSITION_TOLERANCE_M
    return ok, f"{result.detection.id} at ({where.x:.2f}, {where.y:.2f})"


def _check_locate_missing(node: Probe) -> tuple[bool, str]:
    goal = LocateObject.Goal(class_id="unicorn", timeout_s=2.0)
    status, result = run_goal(node, node.locate, goal)
    return status == "SUCCEEDED" and not result.found, f"{status} {result and result.message}"


def _check_locate_cancel(node: Probe) -> tuple[bool, str]:
    goal = LocateObject.Goal(class_id="unicorn", timeout_s=30.0)
    status, _ = run_goal(node, node.locate, goal, cancel_after_s=CANCEL_AFTER_S)
    return status == "CANCELED", status


CHECKS = (
    _check_speak, _check_listen, _check_listen_cancel, _check_pose, _check_pose_cancel,
    _check_face_follow_cancel,
    _check_drive_to_view, _check_detect, _check_locate, _check_locate_missing, _check_locate_cancel,
)  # fmt: skip


def main() -> None:
    """Runs every check and writes /proof/p4_capabilities.json."""
    rclpy.init()
    node = Probe()
    node.waitUntilNav2Active(localizer="slam_toolbox")
    checks = []
    for check in CHECKS:
        ok, detail = check(node)
        checks.append({"check": check.__name__.removeprefix("_check_"), "ok": ok, "detail": detail})
        print(json.dumps(checks[-1]), flush=True)
    report = {"ok": all(c["ok"] for c in checks), "checks": checks}
    Path("/proof/p4_capabilities.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    rclpy.shutdown()
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
