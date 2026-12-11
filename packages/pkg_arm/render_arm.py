#!/usr/bin/env python3
"""Draws the P3 gate: the arm poses per target and the reachability map with the targets.

Runs where matplotlib is installed (evaluation image). Frame of all points: pib's root link,
-y is in front of pib, +x is pib's left, z up.

- draw_poses: one 3D view per reachable target, both arms as link chains and the target
- draw_reach_map: top and front view of each arm's reach map, targets on top
- read_pcd: points and pose counts of an ASCII PCD from reachability_map_moveit
"""

import json
import sys
from pathlib import Path

import matplotlib

# headless container: the backend must be chosen before pyplot is imported
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  # pylint: disable=wrong-import-position

ARM_COLOUR = {"right": "tab:blue", "left": "tab:orange"}


def draw_poses(report: dict, out: Path) -> None:
    """Saves one 3D view per reachable target with both arms and the target point.

    Args:
        report: Content of p3_arm.json.
        out: PNG file to write.
    """
    reached = [t for t in report["targets"] if "target_in_root" in t]
    columns = 3
    rows = -(-len(reached) // columns)
    figure = plt.figure(figsize=(5 * columns, 4.5 * rows))
    for index, target in enumerate(reached, start=1):
        axes = figure.add_subplot(rows, columns, index, projection="3d")
        for arm, points in target["chains"].items():
            xs, ys, zs = zip(*points)
            width = 3 if arm == target["arm"] else 1
            axes.plot(xs, ys, zs, "-o", color=ARM_COLOUR[arm], lw=width, ms=2 * width)
        colour = "green" if target["ok"] else "red"
        axes.scatter(*target["target_in_root"], marker="*", s=200, color=colour)
        error = f"{target['position_error_m'] * 1000:.1f} mm"
        if "angle_error_rad" in target:
            error += f", {target['angle_error_rad']:.3f} rad"
        axes.set_title(f"{target['name']} ({target['frame']})\npalm error {error}", fontsize=9)
        axes.set(xlim=(-0.7, 0.7), ylim=(-0.7, 0.7), zlim=(-0.9, 0.3), xlabel="x", ylabel="y")
        axes.view_init(elev=15, azim=-70)
    figure.tight_layout()
    figure.savefig(out, dpi=90)
    plt.close(figure)


def draw_reach_map(report: dict, maps: dict[str, tuple], out: Path) -> None:
    """Saves top and front views of each arm's reach map with the targets of that arm.

    Args:
        report: Content of p3_arm.json.
        maps: Points [m] and pose counts per arm from read_pcd.
        out: PNG file to write.
    """
    figure, axes = plt.subplots(len(maps), 2, figsize=(11, 5 * len(maps)), squeeze=False)
    for row, (arm, (points, counts)) in enumerate(sorted(maps.items())):
        targets = [t for t in report["targets"] if t["arm"] == arm and t["frame"] == "root"]
        for column, (a, b, label) in enumerate(
            ((0, 1, "top: x, y (-y front)"), (0, 2, "front: x, z"))
        ):
            ax = axes[row][column]
            shown = ax.scatter(
                [p[a] for p in points],
                [p[b] for p in points],
                c=counts,
                s=4,
                cmap="viridis",
                alpha=0.35,
            )
            for target in targets:
                marker, colour = (
                    ("o", "lime") if target["check_reach"] == "REACHABLE" else ("X", "red")
                )
                spot = (target["xyz"][a], target["xyz"][b])
                ax.scatter(*spot, marker=marker, s=90, color=colour, edgecolors="black")
                ax.annotate(target["name"], spot, fontsize=7)
            # the map sets the view: targets far outside it (too_far) stay in the JSON only
            ax.set_xlim(min(p[a] for p in points) - 0.15, max(p[a] for p in points) + 0.15)
            ax.set_ylim(min(p[b] for p in points) - 0.15, max(p[b] for p in points) + 0.15)
            ax.set_title(f"{arm} arm, {label} (o reachable, X rejected)", fontsize=10)
            ax.set_aspect("equal")
        figure.colorbar(shown, ax=axes[row][1], label="palm orientations per voxel")
    figure.tight_layout()
    figure.savefig(out, dpi=90)
    plt.close(figure)


def read_pcd(path: Path) -> tuple[list[tuple[float, float, float]], list[int]]:
    """Reads an ASCII PCD with the fields x y z rgb label (label = poses in the voxel).

    Args:
        path: PCD file.

    Returns:
        Voxel centres [m] and their pose counts.
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    fields = next(line.split()[1:] for line in lines if line.startswith("FIELDS"))
    start = next(i for i, line in enumerate(lines) if line.startswith("DATA")) + 1
    rows = [line.split() for line in lines[start:] if line.strip()]
    x, y, z, label = (fields.index(name) for name in ("x", "y", "z", "label"))
    points = [(float(r[x]), float(r[y]), float(r[z])) for r in rows]
    return points, [int(r[label]) for r in rows]


def main() -> None:
    """Draws p3_arm_poses.png and p3_reach_map.png into the proof directory."""
    proof = Path(sys.argv[1])
    report = json.loads((proof / "p3_arm.json").read_text(encoding="utf-8"))
    draw_poses(report, proof / "p3_arm_poses.png")
    maps = {arm: read_pcd(proof / f"reach_map_{arm}.pcd") for arm in ("right", "left")}
    draw_reach_map(report, maps, proof / "p3_reach_map.png")


if __name__ == "__main__":
    main()
