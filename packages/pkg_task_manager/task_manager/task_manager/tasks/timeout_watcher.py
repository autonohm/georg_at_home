"""Await ROS actions and services from asyncio tasks, always with a timeout.

- as_asyncio_future: wraps an rclpy future (resolved in the spin thread) for asyncio
- send_goal / cancel_goal: goal request with resend, cancel without waiting forever
- wait_for_action_result: send, wait, cancel on abort or timeout
- wait_for_service_result: service call with availability check, timeout and abort
"""

import asyncio
import time
from typing import Any, Callable, Optional

GOAL_RESPONSE_TIMEOUT_S = 10.0
GOAL_SEND_ATTEMPTS = 3
CANCEL_TIMEOUT_S = 2.0
SERVER_WAIT_S = 5.0
SERVICE_AVAILABILITY_TIMEOUT_S = 2.0
POLL_PERIOD_S = 0.05

AbortCheck = Optional[Callable[[], bool]]


async def wait_for_flag(interface: Any, flag_name: str, timeout: float) -> bool:
    """Wait until an attribute of ``interface`` becomes truthy.

    Args:
        interface: Object that owns the flag.
        flag_name: Attribute name to poll.
        timeout: Maximum wait in seconds.

    Returns:
        True if the flag was set in time.
    """
    start = time.time()
    while not getattr(interface, flag_name):
        await asyncio.sleep(0.1)
        if time.time() - start > timeout:
            return False
    return True


def as_asyncio_future(
    rclpy_future: Any, loop: Optional[asyncio.AbstractEventLoop] = None
) -> asyncio.Future:
    """Wrap an rclpy future so an asyncio coroutine can await it.

    Args:
        rclpy_future: Future completed by the rclpy spin thread.
        loop: Event loop of the awaiting coroutine, the current one if None.

    Returns:
        asyncio future with the same result or exception.
    """
    loop = loop or asyncio.get_event_loop()
    async_future = loop.create_future()

    def _resolve(done):
        if async_future.done():
            return
        if done.exception() is not None:
            async_future.set_exception(done.exception())
        else:
            async_future.set_result(done.result())

    def _on_done(done):
        # the loop is closed when the mission ended before ROS answered
        if not loop.is_closed():
            loop.call_soon_threadsafe(_resolve, done)

    rclpy_future.add_done_callback(_on_done)
    return async_future


async def send_goal(
    client: Any, goal: Any, feedback_callback: Optional[Callable[[Any], None]] = None
) -> Any:
    """Send a goal and wait for the goal response, sending again if it gets lost (DDS).

    A resent goal replaces the earlier one on the server.

    Args:
        client: rclpy ActionClient.
        goal: Goal message.
        feedback_callback: Called with each feedback message, or None.

    Returns:
        The goal handle, or None if no response came after all attempts.
    """
    for _ in range(GOAL_SEND_ATTEMPTS):
        request = client.send_goal_async(goal, feedback_callback=feedback_callback)
        try:
            return await asyncio.wait_for(as_asyncio_future(request), GOAL_RESPONSE_TIMEOUT_S)
        except asyncio.TimeoutError:
            print("[ACTION] no goal response, sending again")
    return None


async def cancel_goal(handle: Any) -> bool:
    """Request a cancel and wait a short time for the confirmation.

    Args:
        handle: Goal handle from send_goal.

    Returns:
        True if the server confirmed; False if not (the request was sent anyway).
    """
    try:
        await asyncio.wait_for(as_asyncio_future(handle.cancel_goal_async()), CANCEL_TIMEOUT_S)
    except asyncio.TimeoutError:
        # normal after Ctrl+C: ROS no longer spins, so no answer can arrive
        print("[ACTION] cancel sent, no confirmation")
        return False
    return True


async def wait_for_action_result(
    action_client: Any, goal_msg: Any, timeout: float, abort_check: AbortCheck = None
) -> Any:
    """Run an action goal to its end; cancel it on abort or timeout.

    Args:
        action_client: rclpy ActionClient.
        goal_msg: Goal message.
        timeout: Maximum time for the goal in seconds.
        abort_check: Returns True when the mission is aborted, or None.

    Returns:
        The action result, or None if the server, the goal or the result was missing.
    """
    if not action_client.wait_for_server(timeout_sec=SERVER_WAIT_S):
        return None
    handle = await send_goal(action_client, goal_msg)
    if handle is None or not handle.accepted:
        return None
    result = as_asyncio_future(handle.get_result_async())
    start = time.time()
    while not result.done():
        if (abort_check is not None and abort_check()) or time.time() - start > timeout:
            await cancel_goal(handle)
            return None
        await asyncio.sleep(POLL_PERIOD_S)
    return result.result().result


async def wait_for_service_result(
    service_client: Any, request: Any, timeout: float = 10.0, abort_check: AbortCheck = None
) -> Any:
    """Call a ROS service (e.g. of the pib-backend) and wait for the response.

    Args:
        service_client: rclpy service client.
        request: Request message.
        timeout: Maximum wait for the response in seconds.
        abort_check: Returns True when the mission is aborted, or None.

    Returns:
        The response, or None if unavailable, timed out, aborted or failed.
    """
    loop = asyncio.get_running_loop()
    deadline = loop.time() + SERVICE_AVAILABILITY_TIMEOUT_S
    while not service_client.service_is_ready():
        if (abort_check is not None and abort_check()) or loop.time() >= deadline:
            return None
        await asyncio.sleep(POLL_PERIOD_S)

    future = service_client.call_async(request)
    deadline = loop.time() + timeout
    while not future.done():
        if (abort_check is not None and abort_check()) or loop.time() > deadline:
            future.cancel()
            service_client.remove_pending_request(future)
            return None
        await asyncio.sleep(POLL_PERIOD_S)

    if future.exception() is not None:
        print(f"[SERVICE] Call failed: {future.exception()}")
        return None
    return future.result()
