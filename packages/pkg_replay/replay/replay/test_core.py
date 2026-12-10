"""Tests of the replay filter, without ROS."""

from types import SimpleNamespace

from replay.core import keep_topic, strip_frames


def _tf(parent: str, child: str) -> SimpleNamespace:
    return SimpleNamespace(header=SimpleNamespace(frame_id=parent), child_frame_id=child)


def test_keep_topic_keeps_only_listed_raw_topics():
    keep = ("/merged_scan", "/odom", "/tf")
    assert keep_topic("/merged_scan", keep)
    assert not keep_topic("/map", keep)
    assert not keep_topic("/plan", keep)


def test_strip_frames_drops_transforms_from_or_to_map():
    odom = _tf("odom", "base_footprint")
    kept = strip_frames([_tf("map", "odom"), odom, _tf("/map", "x")], ("map",))
    assert kept == [odom]


def test_strip_frames_keeps_everything_without_map():
    transforms = [_tf("odom", "base_footprint"), _tf("base_footprint", "base_link")]
    assert strip_frames(transforms, ("map",)) == transforms
