"""Tests for the dialog building blocks and that every mission builds (no ROS)."""

import asyncio
from types import SimpleNamespace

from georg_task_manager.mission_selector import MISSIONS
from georg_task_manager.missions.dialog import ask, heard_yes
from georg_task_manager.tasks.listen import extract_name
from georg_task_manager.tasks.speak import Speak


def test_ask_speaks_listens_and_stores_the_parsed_answer():
    answers = {}
    speak, listen, remember = ask("What's your name?", answers, "name", extract_name)
    assert isinstance(speak, Speak) and speak.text == "What's your name?"
    listen.text = "my name is anna"
    asyncio.run(remember.run(None, SimpleNamespace()))
    assert answers == {"name": "Anna"}


def test_ask_stores_an_empty_string_when_nothing_was_understood():
    answers = {}
    _, listen, remember = ask("Drink?", answers, "drink")
    listen.text = ""
    asyncio.run(remember.run(None, SimpleNamespace()))
    assert answers == {"drink": ""}


def test_heard_yes():
    assert heard_yes("Yes!")
    assert heard_yes("yes, I do")
    assert not heard_yes("no")
    assert not heard_yes("yesterday")  # T3: any text used to count as yes
    assert not heard_yes(None)


def test_every_mission_builds():
    for mission_id, (_, factory) in MISSIONS.items():
        assert factory(), mission_id
