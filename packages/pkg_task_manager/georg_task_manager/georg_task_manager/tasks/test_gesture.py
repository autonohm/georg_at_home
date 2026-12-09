"""Tests for the Gesture goals (T1: fields PibGesturesInterface does not have)."""

from georg_task_manager.tasks.Gesture import GestureSpec, gesture_goal
from georg_task_manager.tasks.gestures import close_hand, go_rest, greet_person, look_at, point_to


def test_goal_with_target_uses_the_interface_fields():
    goal = gesture_goal(GestureSpec("look_at", target_mm=(-1000.0, 0.0, 100.0)))
    assert goal.pib_gesture == "look_at"
    assert goal.has_input_vector
    assert (goal.input_vector.x, goal.input_vector.y, goal.input_vector.z) == (-1000.0, 0.0, 100.0)
    assert (goal.pib_side, goal.pib_mode, goal.pib_hand) == ("none", "none", "none")


def test_goal_without_target_has_no_input_vector():
    goal = gesture_goal(GestureSpec("go_rest", mode="arms_down"))
    assert not goal.has_input_vector
    assert (goal.pib_gesture, goal.pib_mode) == ("go_rest", "arms_down")


def test_factories_fill_the_spec_like_the_old_tasks():
    assert look_at((1000, 0, 200)).spec == GestureSpec("look_at", target_mm=(1000, 0, 200))
    assert go_rest().spec == GestureSpec("go_rest", mode="arms_down")
    assert close_hand("left").spec == GestureSpec("close_hand", side="left")
    assert greet_person("right").spec == GestureSpec("greet_person", side="right")
    pointing = point_to((1000, -500, -200), "right", "bent_arm", "open_hand").spec
    assert (pointing.side, pointing.mode, pointing.hand) == ("right", "bent_arm", "open_hand")
