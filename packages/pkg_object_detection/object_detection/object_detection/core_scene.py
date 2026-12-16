"""Turns camera detections into a short English description of the scene. No ROS in here.

- stabilize: median count per label over several frames (removes flicker)
- describe: two sentences, what is seen and where
- count_phrase: "an apple", "two people"
- recent: the frames of the last few seconds
"""

import statistics
from collections import Counter
from typing import Any

DEFAULT_FRAME_WIDTH = 1920  # pixels, if the message does not say

NUMBER_WORDS = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    10: "ten",
}

IRREGULAR_PLURALS = {
    "person": "people",
    "knife": "knives",
    "scissors": "scissors",
    "skis": "skis",
    "sheep": "sheep",
    "mouse": "mice",
    "wine glass": "wine glasses",
    "sandwich": "sandwiches",
    "couch": "couches",
    "bench": "benches",
    "broccoli": "broccoli",
}

# Spoken form of model labels that are not plain English words
# (our own model, GEORG_MODEL_ID). "X of Y" is pluralised on X.
SPOKEN_LABELS = {
    "handcreme": "tube of hand cream",
    "toothpaste": "tube of toothpaste",
    "spongecloth": "sponge cloth",
    "dishwashertab": "dishwasher tab",
    "cornflakes": "pack of cornflakes",
    "instantnoodles": "pack of instant noodles",
    "nuts": "bag of nuts",
    "crisps": "bag of crisps",
    "pringles": "can of Pringles",
    "redbull": "can of Red Bull",
    "cola": "cola",
    "water": "bottle of water",
    "milk": "carton of milk",
    "icetea": "iced tea",
}


def spoken(label: str) -> str:
    """Returns how a model label is said.

    Args:
        label: Label of the detection model.

    Returns:
        The spoken form, e.g. "can of Pringles".
    """
    return SPOKEN_LABELS.get(label, label)


def plural(label: str, count: int) -> str:
    """Returns the label in plural if count is not 1.

    Args:
        label: Spoken label; "X of Y" is pluralised on X.
        count: Number of objects.

    Returns:
        The label, plural for count != 1.
    """
    if count == 1:
        return label
    if label in IRREGULAR_PLURALS:
        return IRREGULAR_PLURALS[label]
    if " of " in label:
        head, tail = label.split(" of ", 1)
        return f"{plural(head, count)} of {tail}"
    return label + ("es" if label.endswith(("s", "x", "ch", "sh")) else "s")


def count_phrase(label: str, count: int) -> str:
    """Returns "a cup", "two cups", ...

    Args:
        label: Spoken label.
        count: Number of objects.

    Returns:
        Number words up to ten, digits above.
    """
    if count == 1:
        return ("an " if label[0] in "aeiou" else "a ") + label
    return f"{NUMBER_WORDS.get(count, str(count))} {plural(label, count)}"


def stabilize(frames: list[Any], min_score: float) -> tuple[dict[str, list[Any]], int]:
    """Keeps per label the median count over all frames; positions from the latest frame.

    Args:
        frames: DetectionArray messages, oldest first.
        min_score: Detections below this score are ignored.

    Returns:
        Label -> best detections of the latest frame, and the frame width in pixels.
    """
    per_frame = [Counter(d.label for d in f.detections if d.score >= min_score) for f in frames]
    last = frames[-1]
    result = {}
    for label in set().union(*per_frame):
        count = int(round(statistics.median(c.get(label, 0) for c in per_frame)))
        dets = sorted(
            (d for d in last.detections if d.label == label and d.score >= min_score),
            key=lambda d: d.score,
            reverse=True,
        )[:count]
        if dets:
            result[label] = dets
    return result, (last.frame_width or DEFAULT_FRAME_WIDTH)


def recent(stamped: list[tuple[float, Any]], now_s: float, window_s: float) -> list[Any]:
    """Keeps the frames received within the last window_s.

    Args:
        stamped: (receive time [s], frame) pairs, oldest first.
        now_s: Current time on the same clock [s].
        window_s: Length of the window [s].

    Returns:
        The frames, oldest first.
    """
    return [frame for stamp_s, frame in stamped if now_s - stamp_s <= window_s]


def describe(stable: dict[str, list[Any]], frame_width: int, max_position_labels: int) -> list[str]:
    """Builds two sentences: what is seen, and where the most frequent things are.

    Args:
        stable: Label -> detections, from stabilize.
        frame_width: Image width in pixels.
        max_position_labels: How many labels get a position.

    Returns:
        The sentences; one sentence if nothing is seen.
    """
    if not stable:
        return ["I can't see anything I recognize right now."]
    # people first, then most frequent
    ordered = sorted(stable.items(), key=lambda kv: (kv[0] != "person", -len(kv[1]), kv[0]))
    seen = [count_phrase(spoken(label), len(dets)) for label, dets in ordered]
    clauses = [_where(label, dets, frame_width) for label, dets in ordered[:max_position_labels]]
    where = ", and ".join(clauses)
    return [f"I can see {_join_natural(seen)}.", where[0].upper() + where[1:] + "."]


def _where(label: str, dets: list[Any], frame_width: int) -> str:
    positions = list(
        dict.fromkeys(
            _horizontal_position(d, frame_width) for d in sorted(dets, key=lambda d: d.x_min)
        )
    )
    if len(dets) == 1:
        return f"the {spoken(label)} is {positions[0]}"
    return f"the {plural(spoken(label), 2)} are {_join_natural(positions)}"


def _join_natural(parts: list[str]) -> str:
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def _horizontal_position(det: Any, frame_width: int) -> str:
    cx = (det.x_min + det.x_max) / 2 / frame_width
    if cx < 1 / 3:
        return "on the left"
    if cx < 2 / 3:
        return "in the middle"
    return "on the right"
