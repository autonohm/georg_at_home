"""Seeing tools of the RAI agent: what is in view, what was seen, look around.

- SeeingTools: detect_objects, locate_object, look_around, find_object (base of AgentTools)
"""

from typing import Any

from .agent_places import Places, landmarks, nearest_place
from .tasks.look_around import LookAround
from .tasks.perception import Detect, ListObjects, Locate, SeenObject


class SeeingTools:
    """Tools around perception; docstrings are the descriptions the LLM reads."""

    run_task: Any  # set by AgentTools
    state: Any
    places: Places
    look_at: Places
    object_classes: tuple[str, ...]

    def detect_objects(self) -> str:
        """List the objects in view now, each with the nearest place.

        Returns:
            The objects, or that there are none.
        """
        if not self.run_task(Detect()):
            return "Detection failed."
        seen = [f"{obj.class_id} near {self._place_of(obj)}" for obj in self.state.detections]
        return "I see: " + ", ".join(seen) if seen else "I see no objects."

    def locate_object(self, class_id: str) -> str:
        """Search an object in view.

        Args:
            class_id: Object class, e.g. "bottle", "mug", "book".

        Returns:
            Where it is, or that it was not found.
        """
        if class_id not in self.object_classes:
            return self._unknown_class(class_id)
        if not self.run_task(Locate(class_id)):
            return f"No {class_id} found."
        obj = self.state.located
        return f"Found {class_id} near {self._place_of(obj)}."

    def look_around(self) -> str:
        """Turn once on the spot and look all around; everything seen is remembered.

        Returns:
            The objects seen during the turn, each with the nearest place.
        """
        turned = self.run_task(LookAround("agent"))
        if not turned and self.state.refusal:
            return f"Could not turn: {self.state.refusal}."
        self.run_task(ListObjects())
        start = self.state.turn_started_s
        seen = [obj for obj in self.state.remembered if obj.stamp_s >= start]
        prefix = "Turned around" if turned else "Turn stopped early"
        return f"{prefix}. Seen: {self._describe(seen)}."

    def find_object(self, class_id: str) -> str:
        """Tell where objects of a class were seen so far (memory of everything Georg saw).

        Args:
            class_id: Object class, e.g. "bottle", "mug", "book", "remote", "fruit_bowl".

        Returns:
            Where they were seen, or advice how to search.
        """
        if class_id not in self.object_classes:
            return self._unknown_class(class_id)
        if not self.run_task(ListObjects((class_id,))):
            return "The object memory did not answer."
        if not self.state.remembered:
            return (
                f"No {class_id} seen yet. Drive to places where it could be, call look_around"
                " there, then call find_object again."
            )
        return f"{class_id} seen: {self._describe(self.state.remembered[:3])}."

    def _place_of(self, obj: SeenObject) -> str:
        return nearest_place(landmarks(self.places, self.look_at), obj.x, obj.y)

    def _unknown_class(self, class_id: str) -> str:
        classes = ", ".join(self.object_classes)
        return f"Unknown object class '{class_id}'. Use one of these English names: {classes}."

    def _describe(self, objects: list[SeenObject]) -> str:
        if not objects:
            return "nothing"
        return ", ".join(
            f"{obj.class_id} near {self._place_of(obj)} ({obj.x:.1f}, {obj.y:.1f})"
            for obj in objects
        )
