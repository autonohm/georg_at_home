"""Decides whether a requested motion may start (L4, independent of the brain).

- Decision: approved flag and reason
- decide_motion: auto approval and goal frame check
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    """Answer to one motion request.

    Attributes:
        approved: True if the motion may start.
        reason: Why, in one short sentence (logged and published).
    """

    approved: bool
    reason: str


def decide_motion(auto_approve: bool, goal_frame: str, allowed_frames: tuple[str, ...]) -> Decision:
    """Decide one motion request.

    Args:
        auto_approve: True approves every valid request (simulation only); False refuses
            because there is no operator confirmation yet.
        goal_frame: Frame of the goal pose; empty if the motion has no goal pose.
        allowed_frames: Frames a goal pose may use, e.g. ("map",).

    Returns:
        The decision with its reason.
    """
    if goal_frame and goal_frame not in allowed_frames:
        return Decision(False, f"goal frame '{goal_frame}' not allowed")
    if not auto_approve:
        return Decision(False, "no operator confirmation (auto_approve is off)")
    return Decision(True, "auto-approved (simulation)")
