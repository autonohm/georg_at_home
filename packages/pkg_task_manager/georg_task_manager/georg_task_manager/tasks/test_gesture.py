"""Tests for the Gesture task's goal (T1: it set fields PibGesturesInterface does not have)."""

from georg_task_manager.tasks.Gesture import gesture_goal


def test_goal_uses_the_interface_fields():
    goal = gesture_goal("look_at", (-1000.0, 0.0, 100.0))
    assert goal.pib_gesture == "look_at"
    assert goal.has_input_vector
    assert (goal.input_vector.x, goal.input_vector.y, goal.input_vector.z) == (-1000.0, 0.0, 100.0)
    assert (goal.pib_side, goal.pib_mode, goal.pib_hand) == ("none", "none", "none")
