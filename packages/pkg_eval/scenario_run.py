#!/usr/bin/env python3
"""Night run (P8): every sim scenario N times, each in its own varied world -> scenarios.csv.

Runs in the evaluation image next to the sim stack. Failed runs are saved from the recorder's
snapshot buffer (MCAP only for failures).

- Night: switches worlds, empties the object memory, runs one instruction, judges it
- main: all scenarios x repeats, writes scenarios.csv and night.json
"""

import argparse
import csv
import json
import time
from pathlib import Path

import yaml
from georg_task_manager_msgs.srv import CancelMission, Instruct, SetMode
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.qos import DurabilityPolicy, QoSProfile
from rosbag2_interfaces.srv import Snapshot
from std_msgs.msg import String
from std_srvs.srv import Trigger

from evaluation.core_scenario import RunFacts, Scenario, judge, load_scenarios, vary_world
from mission_watcher import Watcher
from task_manager.core_places import places_from_world

SCENARIOS = Path("/ws/install/evaluation/share/evaluation/config/scenarios.yaml")
WORLDS = Path("/worlds")  # rw here, the sim's world folder (GEORG_SIM_WORLDS_DIR)
PROOF = Path("/proof")
SWITCH_TIMEOUT_S = 60.0  # world switch and first map after it
COLUMNS = ["scenario", "repeat", "seed", "ok", "reason", "outcome", "duration_s",
           "max_speed_mps", "final_x", "final_y", "said", "snapshot"]  # fmt: skip


class Night:
    """One stack, many runs: world switch, fresh memory, instruction, verdict."""

    def __init__(self, watcher: Watcher, base_world: dict) -> None:
        """Connects to the sim, the recorder and the task manager (mode agent).

        Args:
            watcher: Running watcher of mission_status and speech.
            base_world: World the variants are made from; its places are the goals.
        """
        self.watcher = watcher
        self.base_world = base_world
        self.places = places_from_world(base_world)
        self.world_name = ""
        self.maps = 0
        self.pose = (0.0, 0.0)
        self.snapshots = 0
        node = watcher.node
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.set_world = node.create_publisher(String, "sim/set_world", 10)
        node.create_subscription(String, "sim/world", self.on_world, latched)
        node.create_subscription(OccupancyGrid, "/map", self.on_map, latched)
        node.create_subscription(Odometry, "sim/ground_truth", self.on_truth, 10)
        assert watcher.call(
            SetMode, "task_manager/set_mode", SetMode.Request(mode="agent")
        ).accepted
        # sim/set_world is volatile: a message sent before discovery is lost
        end = time.time() + SWITCH_TIMEOUT_S
        while self.set_world.get_subscription_count() == 0:
            assert time.time() < end, "the sim does not listen on sim/set_world"
            time.sleep(0.2)

    def on_world(self, message: String) -> None:
        """Remembers the world the sim runs.

        Args:
            message: Name of the world.
        """
        self.world_name = message.data

    def on_map(self, _message: OccupancyGrid) -> None:
        """Counts maps; a new one after a switch means SLAM runs again."""
        self.maps += 1

    def on_truth(self, message: Odometry) -> None:
        """Remembers the true position.

        Args:
            message: Ground-truth odometry of the sim.
        """
        self.pose = (message.pose.pose.position.x, message.pose.pose.position.y)

    def run(self, scenario: Scenario, repeat: int, seed: int) -> dict:
        """Runs one scenario in a world varied by seed.

        Args:
            scenario: What to run and how to judge it.
            repeat: Number of the repeat, for file names.
            seed: Seed of the world variant.

        Returns:
            One row of scenarios.csv.
        """
        self._switch(f"{scenario.name}_{repeat}.yaml", scenario, seed)
        self.watcher.call(Trigger, "perception/forget", Trigger.Request())
        since, spoken, start = len(self.watcher.statuses), len(self.watcher.spoken), time.time()
        self.watcher.call(Instruct, "instruct", Instruct.Request(text=scenario.instruction))
        outcome = self.watcher.outcome("agent", since, scenario.timeout_s) or "timeout"
        if outcome == "timeout":
            self.watcher.call(CancelMission, "cancel_mission", CancelMission.Request())
        speeds = [speed for t, speed in self.watcher.recorder.truth if t >= start]
        facts = RunFacts(outcome, self.pose, max(speeds, default=0.0),
                         " ".join(self.watcher.spoken[spoken:]))  # fmt: skip
        verdict = judge(scenario.success, facts, self.places)
        snapshot = ""
        if not verdict:
            self.watcher.call(Snapshot, "/rosbag2_recorder/snapshot", Snapshot.Request())
            self.snapshots += 1
            snapshot = str(self.snapshots)
        return {"scenario": scenario.name, "repeat": repeat, "seed": seed, "ok": verdict.ok,
                "reason": verdict.reason, "outcome": outcome,
                "duration_s": round(time.time() - start, 1),
                "max_speed_mps": round(facts.max_speed_mps, 3), "final_x": round(self.pose[0], 2),
                "final_y": round(self.pose[1], 2), "said": facts.said,
                "snapshot": snapshot}  # fmt: skip

    def _switch(self, name: str, scenario: Scenario, seed: int) -> None:
        world = vary_world(self.base_world, seed, scenario.object_jitter_m, scenario.start_jitter_m)
        (WORLDS / name).write_text(yaml.safe_dump(world, allow_unicode=True), encoding="utf-8")
        maps = self.maps
        self.set_world.publish(String(data=name))
        end = time.time() + SWITCH_TIMEOUT_S
        while self.world_name != name or self.maps == maps:
            assert time.time() < end, f"sim did not switch to {name} or SLAM made no new map"
            time.sleep(0.2)


def main() -> None:
    """Runs the night; see --help."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--world", type=Path, default=Path("/maps/Arena.yaml"))
    parser.add_argument("--repeats", type=int, default=10)
    parser.add_argument("--seed", type=int, default=1, help="seed of the first world")
    parser.add_argument("--only", nargs="*", default=[], help="scenario names; empty = all")
    args = parser.parse_args()
    scenarios = load_scenarios(yaml.safe_load(SCENARIOS.read_text(encoding="utf-8")))
    scenarios = [s for s in scenarios if not args.only or s.name in args.only]
    watcher = Watcher()
    night = Night(watcher, yaml.safe_load(args.world.read_text(encoding="utf-8")))
    summary: dict[str, list[int]] = {}
    with open(PROOF / "scenarios.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        for index, scenario in enumerate(scenarios):
            for repeat in range(args.repeats):
                row = night.run(scenario, repeat, args.seed + 100 * index + repeat)
                writer.writerow(row)
                file.flush()
                summary.setdefault(scenario.name, []).append(int(row["ok"]))
                print(json.dumps(row, ensure_ascii=False), flush=True)
    report = {name: f"{sum(oks)}/{len(oks)}" for name, oks in summary.items()}
    (PROOF / "night.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    watcher.close()


if __name__ == "__main__":
    main()
