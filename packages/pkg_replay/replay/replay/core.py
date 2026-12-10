"""Pure logic of the replay: which parts of a recording are raw sensor data.

Live SLAM on a replay needs the raw sensors only: its own output (/map, map -> odom) and
everything the live stack publishes again must not come from the recording too.

- keep_topic: whether a topic of the recording is replayed
- strip_frames: transforms without the ones the live stack publishes again
"""

from typing import Any, Iterable


def keep_topic(topic: str, keep: Iterable[str]) -> bool:
    """Tells whether a topic of the recording is replayed.

    Args:
        topic: Topic name in the recording, e.g. "/merged_scan".
        keep: Topic names to replay.

    Returns:
        True if the topic is one of keep.
    """
    return topic in keep


def strip_frames(transforms: list[Any], drop_frames: Iterable[str]) -> list[Any]:
    """Removes transforms from or to frames the live stack publishes again.

    Args:
        transforms: geometry_msgs/TransformStamped-like objects (header.frame_id,
            child_frame_id).
        drop_frames: Frame names without leading slash, e.g. ("map",).

    Returns:
        The transforms that touch none of drop_frames, in their order.
    """
    drop = set(drop_frames)
    return [
        t
        for t in transforms
        if t.header.frame_id.lstrip("/") not in drop and t.child_frame_id.lstrip("/") not in drop
    ]
