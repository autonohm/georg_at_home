import asyncio

from task_manager.tasks.test_timeout_watcher import FakeClient, FakeHandle
from task_manager.tree_goals import StepActions


def test_pending_step_goal_is_sent_once_and_waits_for_terminal_result() -> None:
    async def verify() -> None:
        client = FakeClient([None])
        actions = StepActions(client)
        request = actions.send_goal_async("move")
        assert actions.send_goal_async("move") is request
        assert client.sent == 1
        finish = asyncio.create_task(actions.finish())
        await asyncio.sleep(0)
        assert not finish.done()

        handle = FakeHandle()
        request.set_result(handle)
        for _ in range(10):
            if handle.cancel_calls:
                break
            await asyncio.sleep(0)
        assert handle.cancel_calls == 1
        assert not finish.done()
        handle.result_future.set_result("canceled")
        await asyncio.wait_for(finish, 1.0)

    asyncio.run(verify())
