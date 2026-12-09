"""Tests for the Speak and Listen tasks' pure parts: text, goals, name extraction."""

from types import SimpleNamespace

from georg_speech_msgs.action import Listen as ListenAction

from georg_task_manager.tasks.Listen import extract_name, listen_goal
from georg_task_manager.tasks.Speak import resolve_text, speak_goal


def test_resolve_text_accepts_text_or_function_of_state():
    state = SimpleNamespace(name="Ada")
    assert resolve_text("  Hallo ", state) == "Hallo"
    assert resolve_text(lambda s: f"Hi {s.name}", state) == "Hi Ada"
    assert resolve_text(lambda s: None, state) == ""


def test_speak_goal_carries_text_and_language():
    goal = speak_goal("Hello", "en")
    assert (goal.text, goal.language, goal.gender) == ("Hello", "en", "")


def test_listen_goal_asks_for_speech_with_the_wait():
    goal = listen_goal(60.0)
    assert goal.mode == ListenAction.Goal.MODE_SPEECH
    assert goal.timeout_sec == 60.0


def test_extract_name():
    assert extract_name("My name is anna.") == "Anna"
    assert extract_name("I'm Bob") == "Bob"
    assert extract_name("carla") == "Carla"
    assert extract_name("I do not know") is None
    assert extract_name("") is None
