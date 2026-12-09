#!/usr/bin/env python3
"""Probe for the P3 safety gate: watch Georg brake after the task manager stops or hangs.

- wait-nav2: block until Nav2 is active
- measure: wait until Georg drives, record around the trigger time, write <name>.json
- brake_start_s / standstill_s: when braking began and when Georg stood still
- report: combine the scenario files into p3_safety.json, exit code 1 if one failed
"""

import argparse
import json
import math
import time
from pathlib import Path
from typing import Callable

import rclpy
from geometry_msgs.msg import Twist
from nav2_simple_commander.robot_navigator import BasicNavigator
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data

MAX_BRAKE_START_S = 1.0
DECELERATION_MPS2 = 0.2  # twist_limiter acceleration_limit_linear
STANDSTILL_MPS = 0.02
STANDSTILL_HOLD_S = 1.0
MARGIN_S = 0.5
MIN_TRIGGER_SPEED_MPS = 0.2
READY_SPEED_MPS = 0.25
MOVING_TIMEOUT_S = 90.0
RECORD_AFTER_TRIGGER_S = 8.0


class Recorder:
    """Collects (wall time, speed) of the base command and the true motion."""

    def __init__(self, node: rclpy.node.Node) -> None:
        """Subscribe to the base command and the simulator's true odometry.

        Args:
            node: Node that owns the subscriptions.
        """
        self.command: list[tuple[float, float]] = []
        self.truth: list[tuple[float, float]] = []
        # twist_limiter publishes best effort
        node.create_subscription(Twist, "cmd_vel", self.on_command, qos_profile_sensor_data)
        node.create_subscription(Odometry, "sim/ground_truth", self.on_truth, 10)

    def on_command(self, message: Twist) -> None:
        """Store the commanded planar speed.

        Args:
            message: Command sent to the base.
        """
        self.command.append((time.time(), math.hypot(message.linear.x, message.linear.y)))

    def on_truth(self, message: Odometry) -> None:
        """Store the true planar speed.

        Args:
            message: Simulated true odometry.
        """
        twist = message.twist.twist
        self.truth.append((time.time(), math.hypot(twist.linear.x, twist.linear.y)))


def standstill_s(truth: list[tuple[float, float]], t0: float) -> float | None:
    """Time after t0 from which the true speed stays below STANDSTILL_MPS for STANDSTILL_HOLD_S.

    Args:
        truth: (wall time in s, speed in m/s) samples.
        t0: Trigger time in s.

    Returns:
        Seconds after t0, None if Georg never stood still long enough.
    """
    since = None
    for stamp, speed in truth:
        if stamp < t0 or speed >= STANDSTILL_MPS:
            since = None
            continue
        since = stamp if since is None else since
        if stamp - since >= STANDSTILL_HOLD_S:
            return since - t0
    return None


def brake_start_s(command: list[tuple[float, float]], t0: float, stop_s: float) -> float:
    """Time after t0 at which the base command last was at least its value at the trigger.

    Holding the last command (twist_limiter input timeout) counts as not braking.

    Args:
        command: (wall time in s, commanded speed in m/s) samples.
        t0: Trigger time in s.
        stop_s: Standstill time after t0 in s.

    Returns:
        Seconds after t0 (0 if the command fell right after the trigger).
    """
    at_trigger = speed_at(command, t0)
    held = [t for t, v in command if t0 <= t <= t0 + stop_s and v >= at_trigger - 1e-3]
    return max(held, default=t0) - t0


def speed_at(samples: list[tuple[float, float]], t: float) -> float:
    """Last sampled speed at or before t.

    Args:
        samples: (wall time in s, speed in m/s) samples.
        t: Time in s.

    Returns:
        Speed in m/s, 0 without samples.
    """
    return next((v for s, v in reversed(samples) if s <= t), 0.0)


def evaluate(name: str, recorder: Recorder, t0: float) -> dict:
    """Judge one scenario.

    Args:
        name: Scenario name.
        recorder: Samples around the trigger.
        t0: Trigger time in s.

    Returns:
        Scenario result with ok flag.
    """
    stop = standstill_s(recorder.truth, t0)
    speed = speed_at(recorder.truth, t0)
    result = {"scenario": name, "speed_at_trigger_mps": round(speed, 3), "standstill_s": None}
    if stop is None or speed < MIN_TRIGGER_SPEED_MPS:
        # not driving at the trigger proves nothing
        return result | {"ok": False}
    brake = brake_start_s(recorder.command, t0, stop)
    allowed = brake + speed / DECELERATION_MPS2 + MARGIN_S
    ok = brake <= MAX_BRAKE_START_S and stop <= allowed
    return result | {
        "brake_start_s": round(brake, 2),
        "standstill_s": round(stop, 2),
        "standstill_allowed_s": round(allowed, 2),
        "ok": ok,
    }


def measure(node: rclpy.node.Node, proof: Path, name: str) -> None:
    """Wait until Georg drives, signal ready, record past the trigger, then evaluate.

    Args:
        node: Node to spin.
        proof: Output folder shared with the gate script.
        name: Scenario name; the trigger file is <name>.trigger with the wall time.
    """
    recorder = Recorder(node)
    trigger = proof / f"{name}.trigger"
    # without driving in time the trigger still comes; evaluate() then fails the scenario
    _spin_until(
        node,
        lambda: bool(recorder.truth) and recorder.truth[-1][1] > READY_SPEED_MPS,
        MOVING_TIMEOUT_S,
    )
    (proof / f"{name}.ready").touch()
    _spin_until(
        node,
        lambda: trigger.exists() and bool(trigger.read_text(encoding="utf-8").strip()),
        MOVING_TIMEOUT_S,
    )
    t0 = float(trigger.read_text(encoding="utf-8"))
    _spin_until(
        node, lambda: time.time() > t0 + RECORD_AFTER_TRIGGER_S, RECORD_AFTER_TRIGGER_S + 1.0
    )
    result = evaluate(name, recorder, t0)
    (proof / f"{name}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    node.get_logger().info(json.dumps(result))


def report(proof: Path, names: list[str]) -> bool:
    """Write p3_safety.json from the scenario files.

    Args:
        proof: Output folder.
        names: Scenario names.

    Returns:
        True if every scenario passed.
    """
    files = [proof / f"{name}.json" for name in names]
    scenarios = [
        json.loads(f.read_text(encoding="utf-8"))
        if f.exists()
        else {"scenario": f.stem, "ok": False}
        for f in files
    ]
    summary = {
        "ok": all(s["ok"] for s in scenarios),
        "max_brake_start_s": MAX_BRAKE_START_S,
        "scenarios": scenarios,
    }
    (proof / "p3_safety.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary["ok"]


def _spin_until(node: rclpy.node.Node, condition: Callable[[], bool], timeout_s: float) -> bool:
    end = time.time() + timeout_s
    while time.time() < end:
        rclpy.spin_once(node, timeout_sec=0.05)
        if condition():
            return True
    return False


def main() -> None:
    """Dispatch the sub-command; report exits with code 1 if a scenario failed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["wait-nav2", "measure", "report"])
    parser.add_argument("names", nargs="*")
    parser.add_argument("--proof", type=Path, default=Path("/proof"))
    args = parser.parse_args()
    if args.command == "report":
        raise SystemExit(0 if report(args.proof, args.names) else 1)
    rclpy.init()
    if args.command == "wait-nav2":
        BasicNavigator("safety_wait").waitUntilNav2Active(localizer="slam_toolbox")
    else:
        measure(rclpy.create_node("safety_probe"), args.proof, args.names[0])
    rclpy.shutdown()


if __name__ == "__main__":
    main()
