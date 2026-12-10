"""Pure logic of the evaluation rig: bench cases and a fake world for the agent's tools.

- ExpectedCall, BenchCase: one instruction and the tool calls it must lead to
- load_cases: reads bench cases from a parsed YAML
- Thing, things_from_world: objects of a sim world file
- FakeWorld: objects at fixed spots, what Georg sees from where he stands, what he remembers
"""

import math
from dataclasses import dataclass, field

COMPLEXITIES = ("easy", "medium", "hard")  # the levels rai_bench knows


@dataclass(frozen=True)
class ExpectedCall:
    """One tool call the agent must make.

    Attributes:
        tool: Tool name, e.g. "navigate_to_place".
        args: Arguments that must have exactly these values.
        free: Arguments that may be there with any value, e.g. ("text",).
    """

    tool: str
    args: dict = field(default_factory=dict)
    free: tuple[str, ...] = ()


@dataclass(frozen=True)
class BenchCase:
    """One instruction and the tool calls it must lead to, in this order.

    Attributes:
        instruction: What the person says, e.g. "Fahr ins Bad".
        calls: Expected calls in order; other calls in between count as extra.
        complexity: "easy", "medium" or "hard".
        extra_calls: Calls allowed beyond the expected ones.
    """

    instruction: str
    calls: tuple[ExpectedCall, ...]
    complexity: str
    extra_calls: int


@dataclass(frozen=True)
class Thing:
    """An object of the world.

    Attributes:
        class_id: Object class, e.g. "bottle".
        x: Position in the map frame [m].
        y: Position in the map frame [m].
    """

    class_id: str
    x: float
    y: float


def load_cases(data: dict) -> list[BenchCase]:
    """Reads bench cases.

    Args:
        data: Parsed YAML with a "cases" list; each case has instruction, complexity,
            extra_calls and calls (tool, optional args and free).

    Returns:
        The cases in file order.

    Raises:
        ValueError: If a case has an unknown complexity or no calls.
    """
    cases = []
    for raw in data["cases"]:
        if raw["complexity"] not in COMPLEXITIES:
            raise ValueError(f"{raw['instruction']!r}: complexity must be one of {COMPLEXITIES}")
        if not raw["calls"]:
            raise ValueError(f"{raw['instruction']!r}: no calls")
        calls = tuple(
            ExpectedCall(call["tool"], dict(call.get("args", {})), tuple(call.get("free", ())))
            for call in raw["calls"]
        )
        cases.append(BenchCase(raw["instruction"], calls, raw["complexity"], raw["extra_calls"]))
    return cases


def things_from_world(world: dict) -> list[Thing]:
    """Reads the objects of a sim world file.

    Args:
        world: Parsed world file with "scene_objects" (category, position).

    Returns:
        One Thing per scene object.
    """
    return [
        Thing(item["category"], float(item["position"][0]), float(item["position"][1]))
        for item in world["scene_objects"].values()
    ]


class FakeWorld:
    """Objects at fixed spots; Georg sees those within a radius and remembers what he looked at."""

    def __init__(
        self, things: list[Thing], position: tuple[float, float], view_radius_m: float
    ) -> None:
        """Places Georg in the world.

        Args:
            things: Objects of the world.
            position: Where Georg stands, x, y in the map frame [m].
            view_radius_m: How far Georg sees [m].
        """
        self.things = things
        self.position = position
        self.view_radius_m = view_radius_m
        self.memory: dict[Thing, int] = {}
        self.looks = 0

    def drive_to(self, position: tuple[float, float]) -> None:
        """Moves Georg.

        Args:
            position: New x, y in the map frame [m].
        """
        self.position = position

    def in_view(self) -> list[Thing]:
        """Objects Georg sees from where he stands."""
        return [
            t for t in self.things if math.dist((t.x, t.y), self.position) <= self.view_radius_m
        ]

    def look(self) -> int:
        """Remembers everything in view.

        Returns:
            Number of this look; it is the time stamp of what was seen.
        """
        self.looks += 1
        for thing in self.in_view():
            self.memory[thing] = self.looks
        return self.looks

    def recall(self, class_ids: tuple[str, ...]) -> list[tuple[Thing, int]]:
        """Remembered objects with the look they were last seen in, newest first.

        Args:
            class_ids: Only these classes; empty = all.
        """
        found = [(t, n) for t, n in self.memory.items() if not class_ids or t.class_id in class_ids]
        return sorted(found, key=lambda item: -item[1])
