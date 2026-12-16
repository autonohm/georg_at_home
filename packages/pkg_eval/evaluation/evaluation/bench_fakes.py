"""Georg and his perception answered by a FakeWorld, for the rai_bench tasks (no ROS).

- FakeGeorg: speaking, gestures and waiting succeed, driving moves, spinning looks around
- FakePerception: detect, locate and list_objects from what is in view or remembered
"""

from types import SimpleNamespace

from task_manager.georg_perception import SeenObject

from .core import FakeWorld, Thing


class FakeGeorg:
    """Georg's capabilities answered by a FakeWorld; speaking, gestures and waiting succeed."""

    def __init__(self, world: FakeWorld) -> None:
        """Puts Georg into the world.

        Args:
            world: Where Georg is and what there is.
        """
        self.world = world
        self.state = SimpleNamespace(abort_requested=False, map_pose=(*world.position, 0.0))

    async def drive(self, pose: tuple[float, float, float]) -> bool:
        """Moves Georg at once.

        Args:
            pose: Goal (x [m], y [m], yaw [deg]).

        Returns:
            True.
        """
        self.world.drive_to(pose[:2])
        self.state.map_pose = pose
        return True

    async def spin(self, _angle_rad: float) -> bool:
        """Looks all around; everything in view is remembered.

        Returns:
            True.
        """
        self.world.look()
        return True

    async def speak(self, _text: str, _language: str = "") -> bool:
        """Says nothing.

        Returns:
            True.
        """
        return True

    async def gesture(self, _gesture: str, _side: str = "", _mode: str = "") -> bool:
        """Moves nothing.

        Returns:
            True.
        """
        return True

    async def wait(self, _seconds: float) -> bool:
        """Returns at once.

        Returns:
            True.
        """
        return True

    async def listen(self, _wait_s: float) -> str:
        """Nobody speaks.

        Returns:
            Empty text.
        """
        return ""

    def refusal_since(self, _start_s: float) -> str:
        """Safety never refuses here.

        Returns:
            No reason.
        """
        return ""

    def now_s(self) -> float:
        """Time stamp the next look gets.

        Returns:
            Number of the next look.
        """
        return float(self.world.looks + 1)


class FakePerception:
    """What Georg sees and remembers in a FakeWorld."""

    def __init__(self, world: FakeWorld) -> None:
        """Keeps the world.

        Args:
            world: Where Georg is and what there is.
        """
        self.world = world

    async def detect(self) -> list[SeenObject]:
        """Objects in view.

        Returns:
            One SeenObject per object.
        """
        return [_seen(thing) for thing in self.world.in_view()]

    async def locate(self, class_id: str) -> SeenObject | None:
        """First object of the class in view.

        Args:
            class_id: Object class.

        Returns:
            The object; None if there is none.
        """
        found = [thing for thing in self.world.in_view() if thing.class_id == class_id]
        return _seen(found[0]) if found else None

    async def list_objects(self, class_ids: tuple[str, ...] = ()) -> list[SeenObject]:
        """Remembered objects, newest first.

        Args:
            class_ids: Only these classes; empty = all.

        Returns:
            One SeenObject per object with its look as stamp.
        """
        return [_seen(thing, look) for thing, look in self.world.recall(tuple(class_ids))]


def _seen(thing: Thing, look: int = 0) -> SeenObject:
    return SeenObject(thing.class_id, thing.x, thing.y, float(look))
