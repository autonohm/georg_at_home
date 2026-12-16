"""Seeing tools of the RAI agent: what is in view, what was seen, look around.

- SeeingTools: detect_objects, locate_object, look_around, find_object (base of AgentTools)
"""

import math
from typing import Any

from .core_places import Places, landmarks, nearest_place
from .georg_perception import SeenObject


class SeeingTools:
    """Tools around perception; docstrings are the descriptions the LLM reads."""

    run_step: Any  # set by AgentTools
    robot: Any
    perception: Any
    places: Places
    look_at: Places
    object_classes: tuple[str, ...]

    def detect_objects(self) -> str:
        """List the objects in view now, each with the nearest place.

        Returns:
            The objects, or that there are none.
        """
        seen = self.run_step("Detect", self.perception.detect)
        if seen is None:
            return "Detection failed."
        named = [f"{obj.class_id} near {self._place_of(obj)}" for obj in seen]
        return "I see: " + ", ".join(named) if named else "I see no objects."

    def locate_object(self, class_id: str) -> str:
        """Search an object in view.

        Args:
            class_id: Object class, e.g. "bottle", "mug", "book".

        Returns:
            Where it is, or that it was not found.
        """
        if class_id not in self.object_classes:
            return self._unknown_class(class_id)
        obj = self.run_step(f"Locate({class_id})", lambda: self.perception.locate(class_id))
        if obj is None:
            return f"No {class_id} found."
        return f"Found {class_id} near {self._place_of(obj)}."

    def look_around(self) -> str:
        """Turn once on the spot and look all around; everything seen is remembered.

        Returns:
            The objects seen during the turn, each with the nearest place.
        """
        start = self.robot.now_s()
        turned = self.run_step("LookAround", lambda: self.robot.spin(2.0 * math.pi))
        refusal = self.robot.refusal_since(start)
        if not turned and refusal:
            return f"Could not turn: {refusal}."
        remembered = self.run_step("ListObjects", self.perception.list_objects) or []
        seen = [obj for obj in remembered if obj.stamp_s >= start]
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
        remembered = self.run_step(
            f"ListObjects({class_id})", lambda: self.perception.list_objects((class_id,))
        )
        if remembered is None:
            return "The object memory did not answer."
        if not remembered:
            return (
                f"No {class_id} seen yet. Drive to places where it could be, call look_around"
                " there, then call find_object again."
            )
        return f"{class_id} seen: {self._describe(remembered[:3])}."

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
