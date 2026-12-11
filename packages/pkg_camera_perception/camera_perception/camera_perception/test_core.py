from camera_perception.core import Seen, recent, usable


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
