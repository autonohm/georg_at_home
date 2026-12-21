#!/usr/bin/env python3
"""Check MuJoCo physics in world 0744: Georg knocks a vase off the table, the arm reaches a pose.

- vase_state: height and tilt of the vase from sim/objects
- reached: the measured motor angles of a named pose
- main: writes physics.json and two chest pictures; exit code 1 if a step failed
"""

import argparse
import io
import json
import math
from pathlib import Path

import rclpy
import yaml
from PIL import Image as PilImage

from physics_probe import Probe

VASE, TABLE = "vase_1", "DiningRoom_DiningTable"
VASE_ON_TABLE_M = (0.6, 0.3)  # offset from the table centre: its north-east corner
START = (0.2, -3.3, -2.356)  # x, y [m], yaw [rad]: at that corner, the vase in reach of the elbow
ARM_FREE = (4.455, -2.549, 1.571)  # the world's start turned left: nothing above the right arm
TURN_RAD_S, TURN_S = -0.6, 12.0  # in pose ruhe the elbows stand out 0.45 m at vase height
MIN_DROP_M, MIN_TILT_DEG = 0.2, 45.0
POSE_TOLERANCE_CENTIDEG = 300.0


def vase_state(node: Probe) -> dict:
    """Read height and tilt of the vase.

    Args:
        node: Probe with the objects.
    Returns:
        z [m] and tilt from upright [deg].
    """
    centre = node.objects[VASE]
    tilt = math.degrees(2 * math.acos(min(1.0, abs(centre.orientation.w))))
    return {"z_m": round(centre.position.z, 3), "tilt_deg": round(tilt, 1)}


def reached(node: Probe, targets: dict[str, float]) -> dict[str, float]:
    """Compare measured motor angles with a pose.

    Args:
        node: Probe with the joint states.
        targets: Motor angle in radians per motor name.
    Returns:
        Error in centidegrees per motor.
    """
    return {m: round(abs(node.joints[m] - math.degrees(a) * 100), 1) for m, a in targets.items()}


def save(node: Probe, path: Path) -> None:
    """Write the next chest picture as PNG.

    Args:
        node: Probe with the chest camera.
        path: Output file.
    """
    node.picture = b""
    node.wait(lambda: bool(node.picture))
    PilImage.open(io.BytesIO(node.picture)).save(path)


def main() -> None:
    """Run the vase and pose steps and write the result."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("poses", type=Path, help="pib_poses.yaml")
    args = parser.parse_args()
    poses = yaml.safe_load(args.poses.read_text(encoding="utf-8"))["poses"]
    rclpy.init()
    node = Probe()
    node.wait(lambda: VASE in node.objects and bool(node.joints))
    node.place_georg(ARM_FREE)
    report: dict = {"arm_hoch": node.pose("arm_hoch")}
    node.wait(lambda: False, 3.0)
    report["arm_hoch_error_centideg"] = reached(node, poses["arm_hoch"])
    report["ruhe"] = node.pose("ruhe")
    node.place_georg(START)
    report["vase_put"] = node.put(VASE, TABLE, VASE_ON_TABLE_M)
    node.wait(lambda: False, 2.0)
    report["before"] = vase_state(node)
    save(node, args.folder / "chest_before.png")
    node.turn(TURN_RAD_S, TURN_S)
    report["after"] = vase_state(node)
    node.place_georg(START)  # look at the table corner again
    save(node, args.folder / "chest_after.png")
    report["ok"] = bool(
        report["ruhe"]
        and report["vase_put"]
        and report["before"]["z_m"] - report["after"]["z_m"] > MIN_DROP_M
        and report["after"]["tilt_deg"] > MIN_TILT_DEG
        and report["arm_hoch"]
        and max(report["arm_hoch_error_centideg"].values()) < POSE_TOLERANCE_CENTIDEG
    )
    (args.folder / "physics.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    rclpy.shutdown()
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
