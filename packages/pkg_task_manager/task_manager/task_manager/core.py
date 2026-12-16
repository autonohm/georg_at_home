"""Status of a mission or agent run, as mission_status reports it. No ROS in here.

- Outcome: how a run ended
- Progress: what is reported while a run goes on and at its end
"""

from dataclasses import dataclass
from enum import Enum


class Outcome(Enum):
    """How a run ended; None while it runs."""

    SUCCEEDED = "succeeded"
    FAILED = "failed"
    ABORTED = "aborted"


@dataclass(frozen=True)
class Progress:
    """State of the running mission or agent run."""

    task: str  # what runs now; "Idle" at the end
    step: int  # steps started so far
    total: int  # steps known so far
    outcome: Outcome | None = None  # set only in the final report
    message: str = ""
