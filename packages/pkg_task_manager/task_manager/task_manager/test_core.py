"""Tests for the status types."""

from task_manager.core import Outcome, Progress


def test_progress_is_running_until_an_outcome_is_set():
    assert Progress("Speak", 1, 1).outcome is None
    assert Progress("Idle", 2, 2, Outcome.FAILED, "why").message == "why"
