#!/usr/bin/env python3
"""Probe for the P7 gate: "Finde die Flasche" with no bottle in the place list.

- true_bottles: bottle positions of the world (sim truth, only the gate reads them)
- run_find: instruct the agent, wait for the end, read the object memory
- check: success, a remembered bottle at a true one, its place named in what Georg said
"""

import json
import math
from pathlib import Path

import yaml
from georg_perception_msgs.srv import ListObjects
from georg_task_manager_msgs.srv import Instruct, SetMode

from mission_watcher import Watcher
from task_manager.core_places import (
    furniture_centres,
    landmarks,
    nearest_place,
    places_from_world,
)

PROOF = Path("/proof")
WORLD = Path("/maps/Arena.yaml")
INSTRUCTION = "Finde die Flasche"
RUN_TIMEOUT_S = 900.0  # several drives and turns
MATCH_M = 0.3  # remembered bottle at a true bottle
PLACE_CLEARANCE_M = 0.5  # no place may sit on a bottle: its spot must not be known before


def true_bottles(world: dict) -> list[tuple[float, float]]:
    """Reads the bottles of the sim world.

    Args:
        world: Parsed world file.

    Returns:
        x, y of every scene object of category bottle [m].
    """
    return [
        (float(item["position"][0]), float(item["position"][1]))
        for item in world["scene_objects"].values()
        if item["category"] == "bottle"
    ]


def run_find(watcher: Watcher) -> dict:
    """Instructs the agent and collects what happened.

    Args:
        watcher: Running watcher.

    Returns:
        Outcome, message, tasks, spoken sentences and the remembered bottles.
    """
    watcher.call(SetMode, "task_manager/set_mode", SetMode.Request(mode="agent"))
    since = len(watcher.statuses)
    response = watcher.call(Instruct, "instruct", Instruct.Request(text=INSTRUCTION))
    # a repeated call after a lost answer finds the run already active
    started = response.accepted or "active" in response.reason
    outcome = watcher.outcome("agent", since, RUN_TIMEOUT_S) if started else None
    statuses = [s for s in watcher.statuses[since:] if s.mission_id == "agent"]
    memory = watcher.call(
        ListObjects, "perception/list_objects", ListObjects.Request(class_ids=["bottle"])
    )
    remembered = [d.results[0].pose.pose.position for d in memory.objects.detections]
    return {
        "instruction": INSTRUCTION,
        "outcome": outcome,
        "message": statuses[-1].message if statuses else "",
        "tasks": [s.current_task for s in statuses if s.current_task != "Idle"],
        "spoken": list(watcher.spoken),
        "remembered_bottles": [(round(p.x, 2), round(p.y, 2)) for p in remembered],
    }


def check(run: dict, world: dict) -> dict:
    """Checks the run against the world.

    Args:
        run: Result of run_find.
        world: Parsed world file.

    Returns:
        The run with the found bottle, its place and ok.
    """
    places, truth = places_from_world(world), true_bottles(world)
    names = landmarks(places, furniture_centres(world, places))  # as the agent names them
    clear = all(math.dist(p, b) > PLACE_CLEARANCE_M for p in places.values() for b in truth)
    found = [r for r in run["remembered_bottles"] if any(math.dist(r, b) <= MATCH_M for b in truth)]
    text = " ".join(run["spoken"] + [run["message"]])
    named = [nearest_place(names, *r) for r in found if nearest_place(names, *r) in text]
    return {
        **run,
        "no_place_on_a_bottle": clear,
        "bottles_at_true_positions": found,
        "named_places": named,
        "ok": clear and run["outcome"] == "succeeded" and bool(found) and bool(named),
    }


def main() -> None:
    """Runs the instruction and writes p7_find.json.

    Raises:
        SystemExit: 1 if the check failed.
    """
    world = yaml.safe_load(WORLD.read_text(encoding="utf-8"))
    watcher = Watcher()
    try:
        report = check(run_find(watcher), world)
    finally:
        watcher.close()
    (PROOF / "p7_find.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
