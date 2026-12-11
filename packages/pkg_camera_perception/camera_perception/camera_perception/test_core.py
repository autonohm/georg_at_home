import pytest

from camera_perception.core import Placed, Seen, match, recent, usable


def _seen(class_id="cup", score=0.8, size=(0.1, 0.1, 0.1), stamp_s=10.0):
    return Seen(class_id, score, (1.0, 2.0, 0.8), size, stamp_s)


def test_usable_drops_weak_and_oversized_boxes():
    assert usable(_seen(), min_score=0.5, max_size_m=0.6)
    assert not usable(_seen(score=0.4), min_score=0.5, max_size_m=0.6)
    assert not usable(_seen(size=(0.1, 1.2, 0.1)), min_score=0.5, max_size_m=0.6)


def test_recent_keeps_young_detections_of_the_classes_best_first():
    old, weak, best, other = (
        _seen(stamp_s=5.0),
        _seen(score=0.6),
        _seen(score=0.9),
        _seen(class_id="bowl"),
    )
    found = recent([old, weak, best, other], now_s=10.5, max_age_s=1.0, class_ids=["cup"])
    assert found == [best, weak]
    assert len(recent([old, weak, other], now_s=10.5, max_age_s=1.0, class_ids=[])) == 2


def test_match_pairs_same_class_within_radius_once():
    truth = [Placed("cup", 0.0, 0.0, 0.8), Placed("cup", 2.0, 0.0, 0.8), Placed("bowl", 5, 5, 0)]
    found = [
        Placed("cup", 0.1, 0.0, 0.8),
        Placed("cup", 0.0, 0.05, 0.8),  # second hit on the same cup
        Placed("bowl", 0.0, 0.0, 0.8),  # wrong class at the cup
    ]
    report = match(truth, found, radius_m=0.3)
    assert report["true_objects"] == 3 and report["found"] == 1
    assert report["recall"] == pytest.approx(1 / 3)
    assert report["mean_error_m"] == pytest.approx(0.05)
    assert report["false_positives"] == 2
    assert report["classes"]["cup"] == {"true": 2, "found": 1, "false_positives": 1}


def test_match_without_truth_has_no_recall():
    assert match([], [], radius_m=0.3)["recall"] is None
