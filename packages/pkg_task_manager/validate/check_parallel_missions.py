"""Prove XML reload, sequential parallel blocks and cancellation with real sim topics."""

import json
import time
from collections.abc import Callable
from pathlib import Path

from action_msgs.msg import GoalStatus, GoalStatusArray
from georg_task_manager_msgs.msg import TaskEvent
from georg_task_manager_msgs.srv import CancelMission, ListMissions, StartMission
from rclpy.qos import DurabilityPolicy, QoSProfile

from mission_watcher import Watcher
from motion_samples import speed_at, standstill_s

MISSION = "live_parallel_proof"
MOUNT = Path("/proof/missions")


def wait_until(condition: Callable[[], bool], label: str, seconds: float = 20.0) -> None:
    """Wait for a specific observable condition.

    Args:
        condition: Predicate over collected ROS samples.
        label: Condition to report on timeout.
        seconds: Deadline in wall-clock seconds.

    Raises:
        AssertionError: If the condition never becomes true.
    """
    deadline = time.monotonic() + seconds
    while not condition():
        assert time.monotonic() < deadline, label
        time.sleep(0.05)


def write_mission(xml: str) -> None:
    """Replace the mission on the bind mount with one complete XML snapshot.

    Args:
        xml: New contents of the mission file.
    """
    temp = MOUNT / "new_mission.tmp"
    temp.write_text(xml, encoding="utf-8")
    temp.replace(MOUNT / f"{MISSION}.xml")


def start(watcher: Watcher, mission_id: str) -> int:
    """Start a mission and return the index of its first new status.

    Args:
        watcher: Subscribed task manager probe.
        mission_id: ID to pass to StartMission.

    Returns:
        Starting offset into the status samples.
    """
    since = len(watcher.statuses)
    reply = watcher.call(
        StartMission, "/start_mission", StartMission.Request(mission_id=mission_id)
    )
    assert reply.accepted, reply.reason
    return since


def overlap(events: list[TaskEvent]) -> dict[str, float]:
    """Verify overlap and ordering from correlated start and terminal events.

    Args:
        events: Task events of the successful proof run.

    Returns:
        Overlap in seconds by block.
    """
    intervals = {}
    for event in events:
        stamp = event.stamp.sec + 1e-9 * event.stamp.nanosec
        intervals.setdefault(event.step_id, {"task": event.task})[event.state] = stamp
    drives = sorted(
        (row for row in intervals.values() if row["task"].startswith("NavigateToPose(")),
        key=lambda row: row[TaskEvent.STARTED],
    )
    waits = sorted(
        (row for row in intervals.values() if row["task"].startswith("Wait(")),
        key=lambda row: row[TaskEvent.STARTED],
    )
    assert len(drives) == len(waits) == 2, intervals
    assert min(drives[1][TaskEvent.STARTED], waits[1][TaskEvent.STARTED]) >= max(
        drives[0][TaskEvent.SUCCEEDED], waits[0][TaskEvent.SUCCEEDED]
    )
    times = [
        min(drive[TaskEvent.SUCCEEDED], wait[TaskEvent.SUCCEEDED])
        - max(drive[TaskEvent.STARTED], wait[TaskEvent.STARTED])
        for drive, wait in zip(drives, waits, strict=True)
    ]
    assert min(times) > 0, times
    return {
        "first_block_overlap_s": round(times[0], 3),
        "second_block_overlap_s": round(times[1], 3),
    }


def cancel_run(watcher: Watcher, nav_statuses: list[GoalStatus]) -> float:
    """Cancel a moving Nav2 goal and wait for cancellation and standstill.

    Args:
        watcher: Probe supplying ground-truth speed.
        nav_statuses: Nav2 status snapshots flattened since starting the probe.

    Returns:
        Seconds until standstill.
    """
    wait_until(
        lambda: (
            speed_at(watcher.recorder.truth, time.time()) > 0.1
            and any(item.status == GoalStatus.STATUS_EXECUTING for item in nav_statuses)
        ),
        "robot moving on the active Nav2 goal",
    )
    active = next(
        item for item in reversed(nav_statuses) if item.status == GoalStatus.STATUS_EXECUTING
    )
    trigger = time.time()
    reply = watcher.call(
        CancelMission, "/cancel_mission", CancelMission.Request(mission_id=MISSION)
    )
    assert reply.accepted, reply.reason
    wait_until(
        lambda: any(
            item.goal_info.goal_id == active.goal_info.goal_id
            and item.status == GoalStatus.STATUS_CANCELED
            for item in nav_statuses
        ),
        "Nav2 goal reached CANCELED",
    )
    wait_until(lambda: standstill_s(watcher.recorder.truth, trigger) is not None, "robot stopped")
    return round(standstill_s(watcher.recorder.truth, trigger), 3)


def prove(watcher: Watcher) -> dict:
    """Execute the success and cancel cases against the running sim containers.

    Args:
        watcher: Probe observing task statuses, speech and motion.

    Returns:
        Measured proof for both runs.
    """
    events, nav_statuses = [], []
    watcher.node.create_subscription(TaskEvent, "/task_manager/task_events", events.append, 50)
    qos = QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    watcher.node.create_subscription(
        GoalStatusArray,
        "/navigate_to_pose/_action/status",
        lambda msg: nav_statuses.extend(msg.status_list),
        qos,
    )
    request = ListMissions.Request()
    assert MISSION not in watcher.call(ListMissions, "/list_missions", request).mission_ids
    assert (
        watcher.outcome("start_task_manager", start(watcher, "start_task_manager"), 30)
        == "succeeded"
    )
    xml = Path("parallel_missions_fixture.xml").read_text(encoding="utf-8")
    write_mission(xml)
    assert MISSION in watcher.call(ListMissions, "/list_missions", request).mission_ids
    assert watcher.outcome(MISSION, start(watcher, MISSION), 95) == "succeeded"
    first_run_id = events[0].run_id
    report = overlap(events)
    events.clear()
    nav_statuses.clear()

    changed = "The running mission server loaded this new text."
    write_mission(xml.replace("I am going to the entrance.", changed))
    since = start(watcher, MISSION)
    wait_until(lambda: changed in watcher.spoken, "updated speech was published")
    report["standstill_after_cancel_s"] = cancel_run(watcher, nav_statuses)
    assert watcher.outcome(MISSION, since, 15) == "aborted"
    assert any(event.state == TaskEvent.CANCELED for event in events)
    assert not any(event.task == "NavigateToPose(Esstisch)" for event in events)
    assert first_run_id != events[0].run_id
    return report | {"hot_reload": True, "nav2_goal_canceled": True, "legacy_mission": True}


def main() -> None:
    """Run the proof and write its measured results."""
    watcher = Watcher()
    try:
        output = json.dumps(prove(watcher), indent=2) + "\n"
        Path("/proof/parallel_missions.json").write_text(output, encoding="utf-8")
    finally:
        watcher.close()


if __name__ == "__main__":
    main()
