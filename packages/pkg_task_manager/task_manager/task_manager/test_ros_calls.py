"""Tests for timeout_watcher with fake rclpy futures and action clients (no ROS)."""

import asyncio

import pytest

from task_manager import ros_calls as tw


class FakeFuture:
    """rclpy-like future: callbacks run when a result or exception is set."""

    def __init__(self):
        self._done, self._result, self._exception, self._callbacks = False, None, None, []

    def add_done_callback(self, callback):
        self._callbacks.append(callback)
        if self._done:
            callback(self)

    def done(self):
        return self._done

    def result(self):
        return self._result

    def exception(self):
        return self._exception

    def set_result(self, result):
        self._done, self._result = True, result
        for callback in self._callbacks:
            callback(self)

    def set_exception(self, exception):
        self._done, self._exception = True, exception
        for callback in self._callbacks:
            callback(self)


class FakeHandle:
    def __init__(self, result=None, cancel_answers=True):
        self.accepted = True
        self.result_future = FakeFuture()
        if result is not None:
            self.result_future.set_result(result)
        self.cancel_answers = cancel_answers
        self.cancel_calls = 0

    def get_result_async(self):
        return self.result_future

    def cancel_goal_async(self):
        self.cancel_calls += 1
        future = FakeFuture()
        if self.cancel_answers:
            future.set_result("cancelled")
        return future


class FakeClient:
    """Answers send_goal_async with the scripted handles; None = response lost."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.sent = 0

    def wait_for_server(self, timeout_sec):
        del timeout_sec
        return True

    def send_goal_async(self, goal, feedback_callback=None):
        del goal, feedback_callback
        self.sent += 1
        future = FakeFuture()
        answer = self.answers.pop(0)
        if answer is not None:
            future.set_result(answer)
        return future


class Response:
    def __init__(self, result, status=4):  # 4 = GoalStatus.STATUS_SUCCEEDED
        self.result, self.status = result, status


@pytest.fixture(autouse=True)
def short_timeouts(monkeypatch):
    monkeypatch.setattr(tw, "GOAL_RESPONSE_TIMEOUT_S", 0.05)
    monkeypatch.setattr(tw, "CANCEL_TIMEOUT_S", 0.05)


def test_send_goal_resends_after_lost_response():
    handle = FakeHandle()
    client = FakeClient([None, handle])
    assert asyncio.run(tw.send_goal(client, "goal")) is handle
    assert client.sent == 2


def test_send_goal_gives_up_after_all_attempts():
    client = FakeClient([None] * tw.GOAL_SEND_ATTEMPTS)
    assert asyncio.run(tw.send_goal(client, "goal")) is None
    assert client.sent == tw.GOAL_SEND_ATTEMPTS


def test_cancel_goal_returns_false_without_confirmation():
    handle = FakeHandle(cancel_answers=False)
    assert asyncio.run(tw.cancel_goal(handle)) is False
    assert handle.cancel_calls == 1


def test_cancel_goal_returns_true_with_confirmation():
    assert asyncio.run(tw.cancel_goal(FakeHandle())) is True


def test_wait_for_action_result_returns_result():
    client = FakeClient([FakeHandle(result=Response("done"))])
    assert asyncio.run(tw.wait_for_action_result(client, "goal", timeout=1.0)) == "done"


def test_wait_for_action_result_is_none_when_the_server_cancelled_the_goal():
    # pkg_safety cancels Nav2 goals while locked; the empty result must not count
    client = FakeClient([FakeHandle(result=Response("empty", status=5))])
    assert asyncio.run(tw.wait_for_action_result(client, "goal", timeout=1.0)) is None


def test_wait_for_action_result_abort_cancels_without_confirmation():
    handle = FakeHandle(cancel_answers=False)
    client = FakeClient([handle])
    result = asyncio.run(
        asyncio.wait_for(
            tw.wait_for_action_result(client, "goal", timeout=10.0, abort_check=lambda: True), 1.0
        )
    )
    assert result is None
    assert handle.cancel_calls == 1


def test_wait_for_action_result_timeout_cancels():
    handle = FakeHandle()
    result = asyncio.run(tw.wait_for_action_result(FakeClient([handle]), "goal", timeout=0.2))
    assert result is None
    assert handle.cancel_calls == 1


def test_wait_for_action_result_lost_goal_response_returns_none():
    client = FakeClient([None] * tw.GOAL_SEND_ATTEMPTS)
    assert asyncio.run(tw.wait_for_action_result(client, "goal", timeout=1.0)) is None


def test_as_asyncio_future_forwards_exception():
    async def run():
        future = FakeFuture()
        wrapped = tw.as_asyncio_future(future)
        future.set_exception(ValueError("boom"))
        return await wrapped

    with pytest.raises(ValueError):
        asyncio.run(run())
