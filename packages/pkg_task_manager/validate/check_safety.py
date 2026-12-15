#!/usr/bin/env python3
"""Probe for the P3 safety gate: watch Georg brake after the task manager stops or hangs.

- wait-nav2: block until Nav2 is active
- measure: wait until Georg drives, record the true speed around the trigger, write <name>.json
- report: combine the scenario files into p3_safety.json, exit code 1 if one failed
"""

import argparse
import json
import time
from pathlib import Path
from typing import Callable

import rclpy
from nav2_simple_commander.robot_navigator import BasicNavigator
from rclpy.node import Node

from motion_samples import Recorder, brake_start_s, speed_at, standstill_s

MAX_BRAKE_START_S = 1.0
DECELERATION_MPS2 = 0.2  # twist_limiter acceleration_limit_linear
MARGIN_S = 0.5
MIN_TRIGGER_SPEED_MPS = 0.2
READY_SPEED_MPS = 0.25
MOVING_TIMEOUT_S = 90.0
RECORD_AFTER_TRIGGER_S = 8.0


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
    brake = brake_start_s(recorder.truth, t0, stop)
    allowed = brake + speed / DECELERATION_MPS2 + MARGIN_S
    ok = brake <= MAX_BRAKE_START_S and stop <= allowed
    return result | {
        "brake_start_s": round(brake, 2),
        "standstill_s": round(stop, 2),
        "standstill_allowed_s": round(allowed, 2),
        "ok": ok,
    }


def measure(node: Node, proof: Path, name: str) -> None:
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


def _spin_until(node: Node, condition: Callable[[], bool], timeout_s: float) -> bool:
    end = time.time() + timeout_s
    while time.time() < end:
        rclpy.spin_once(node, timeout_sec=0.05)
        if condition():
            return True
    return False


def main() -> None:
    """Dispatch the sub-command.

    Raises:
        SystemExit: report exits with code 1 if a scenario failed.
    """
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
