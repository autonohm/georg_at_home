"""Tests for the scene description text (no ROS)."""

from types import SimpleNamespace

from object_detection.core_scene import count_phrase, describe, recent, stabilize


def det(label, x_min, score=0.9):
    return SimpleNamespace(label=label, score=score, x_min=x_min, x_max=x_min + 100)


def frame(*detections):
    return SimpleNamespace(detections=list(detections), frame_width=900)


def test_count_phrase_uses_articles_words_and_plurals():
    assert count_phrase("apple", 1) == "an apple"
    assert count_phrase("person", 2) == "two people"
    assert count_phrase("pack of cornflakes", 3) == "three packs of cornflakes"
    assert count_phrase("box", 12) == "12 boxes"


def test_stabilize_takes_the_median_count_and_drops_low_scores():
    frames = [
        frame(det("cup", 0), det("cup", 500)),
        frame(det("cup", 0)),
        frame(det("cup", 0), det("cup", 500), det("dog", 0, 0.1)),
    ]
    stable, width = stabilize(frames, min_score=0.5)
    assert {label: len(dets) for label, dets in stable.items()} == {"cup": 2}
    assert width == 900


def test_describe_names_people_first_and_says_where_things_are():
    stable = {"cup": [det("cup", 700)], "person": [det("person", 0), det("person", 400)]}
    assert describe(stable, 900, max_position_labels=2) == [
        "I can see two people and a cup.",
        "The people are on the left and in the middle, and the cup is on the right.",
    ]


def test_describe_without_detections():
    assert describe({}, 900, 2) == ["I can't see anything I recognize right now."]


def test_recent_keeps_only_the_window():
    assert recent([(1.0, "old"), (9.0, "a"), (10.0, "b")], 10.0, 1.5) == ["a", "b"]
