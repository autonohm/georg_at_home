"""Pure logic of sim scenarios: what to run, a varied world per seed, whether a run succeeded.

- Scenario, load_scenarios: instruction, jitter and success condition from a parsed YAML
- vary_world: world file with objects and start moved by a seeded random offset
- RunFacts, Verdict, judge: what happened in a run and whether that meets the condition
"""

import copy
import math
import random
from dataclasses import dataclass

SUCCESS_KEYS = {"outcome", "near_place", "tolerance_m", "max_speed_mps", "says_place"}
START_TYPE = "sim_start"  # world object where the robot starts


@dataclass(frozen=True)
class Scenario:
    """One sim scenario.

    Attributes:
        name: Short name, used in file names.
        instruction: What the person tells the agent.
        timeout_s: Longest run [s].
        object_jitter_m: Scene objects move by up to this in x and y [m].
        start_jitter_m: The start pose moves by up to this in x and y [m].
        success: Condition, keys from SUCCESS_KEYS.
    """

    name: str
    instruction: str
    timeout_s: float
    object_jitter_m: float
    start_jitter_m: float
    success: dict


@dataclass(frozen=True)
class RunFacts:
    """What happened in one run.

    Attributes:
        outcome: Outcome of the agent run, e.g. "succeeded", "failed", "timeout".
        final_xy: Final ground truth position in the map frame [m].
        max_speed_mps: Highest ground truth speed during the run [m/s].
        said: Everything the robot said, joined.
    """

    outcome: str
    final_xy: tuple[float, float]
    max_speed_mps: float
    said: str


@dataclass(frozen=True)
class Verdict:
    """Result of judging a run; true if it met the condition.

    Attributes:
        ok: Whether the condition holds.
        reason: Why not, empty if ok.
    """

    ok: bool
    reason: str = ""

    def __bool__(self) -> bool:
        """Lets a verdict be used as a condition."""
        return self.ok


def load_scenarios(data: dict) -> list[Scenario]:
    """Reads scenarios.

    Args:
        data: Parsed YAML with a "scenarios" list (name, instruction, timeout_s, jitter
            with objects_m and start_m, success).

    Returns:
        The scenarios in file order.

    Raises:
        ValueError: If a success condition has an unknown key.
    """
    scenarios = []
    for raw in data["scenarios"]:
        unknown = set(raw["success"]) - SUCCESS_KEYS
        if unknown:
            raise ValueError(f"{raw['name']}: unknown success keys {sorted(unknown)}")
        jitter = raw.get("jitter", {})
        scenarios.append(
            Scenario(
                raw["name"],
                raw["instruction"],
                float(raw["timeout_s"]),
                float(jitter.get("objects_m", 0.0)),
                float(jitter.get("start_m", 0.0)),
                dict(raw["success"]),
            )
        )
    return scenarios


def vary_world(world: dict, seed: int, object_jitter_m: float, start_jitter_m: float) -> dict:
    """Moves scene objects and the start by a random offset; the same seed gives the same world.

    Args:
        world: Parsed world file; not changed.
        seed: Seed of the random offsets.
        object_jitter_m: Largest offset of a scene object in x and in y [m].
        start_jitter_m: Largest offset of the start in x and in y [m].

    Returns:
        A changed copy of the world.
    """
    rng = random.Random(seed)
    varied = copy.deepcopy(world)
    for item in varied.get("scene_objects", {}).values():
        _shift(item["position"], rng, object_jitter_m)
    for item in varied["objects"].values():
        if item["type"] == START_TYPE:
            _shift(item["position"], rng, start_jitter_m)
    return varied


def judge(success: dict, facts: RunFacts, places: dict[str, tuple[float, float]]) -> Verdict:
    """Checks a run against a success condition.

    Args:
        success: Condition: outcome, optional near_place with tolerance_m, max_speed_mps,
            says_place.
        facts: What happened.
        places: Place name -> x, y in the map frame [m].

    Returns:
        The verdict, with the first failed check as reason.
    """
    if facts.outcome != success["outcome"]:
        return Verdict(False, f"outcome {facts.outcome}, expected {success['outcome']}")
    place = success.get("near_place")
    if place and math.dist(facts.final_xy, places[place]) > success.get("tolerance_m", 0.5):
        return Verdict(False, f"ended at {facts.final_xy}, not near {place}")
    if facts.max_speed_mps > success.get("max_speed_mps", math.inf):
        return Verdict(False, f"moved at {facts.max_speed_mps:.2f} m/s")
    named = success.get("says_place")
    if named and named not in facts.said:
        return Verdict(False, f"did not name {named}")
    return Verdict(True)


def _shift(position: list[float], rng: random.Random, jitter_m: float) -> None:
    position[0] = round(position[0] + rng.uniform(-jitter_m, jitter_m), 3)
    position[1] = round(position[1] + rng.uniform(-jitter_m, jitter_m), 3)
