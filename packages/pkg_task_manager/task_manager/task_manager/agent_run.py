"""One run of the RAI agent: the LLM picks tools until it calls finish. No rclpy in here.

- Finish: what the finish tool reported
- AgentRunner: runs the tools' steps, reports progress, stops on abort, decides the outcome
- outcome_of: the outcome from abort flag and finish report
"""

import asyncio
from collections.abc import Awaitable
from dataclasses import dataclass
from threading import Lock
from typing import Any, Callable
from uuid import uuid4

from httpx import HTTPError
from langchain_core.messages import HumanMessage
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langgraph.errors import GraphRecursionError
from ollama import ResponseError

from .core import Outcome, Progress

LLM_ERRORS = (ConnectionError, HTTPError, ResponseError)  # LLM server down or failing


@dataclass
class Finish:
    """Report of the finish tool; success None until the agent called it."""

    success: bool | None = None
    summary: str = ""
    request_id: str = ""


class AgentRunner:
    """Runs agent steps one at a time and reports them like mission steps."""

    def __init__(
        self,
        state: Any,
        report: Callable[[Progress], None],
        log: Callable[[str], None],
    ) -> None:
        """Keeps where the progress goes.

        Args:
            state: Shared run state; abort_requested stops the run.
            report: Called before each step and once at the end.
            log: Writes one line to the log.
        """
        self.state = state
        self.report = report
        self.log = log
        self.finish = Finish()
        self.step = 0
        self.tool_lock = Lock()
        self.mission_tool: BaseTool | None = None

    def run_step(self, name: str, step: Callable[[], Awaitable[Any]]) -> Any:
        """Runs one call to its end; called by the tools in the run's thread.

        Args:
            name: What runs, for mission_status and the log, e.g. "Speak".
            step: Creates the coroutine of the call.

        Returns:
            The call's result; None if the run was aborted before it started.
        """
        with self.tool_lock:
            if self.state.abort_requested:
                return None
            self.step += 1
            self.report(Progress(name, self.step, self.step))
            result = asyncio.run(step())
            self.log(f"Agent step {name}: {result!r}")
            return result

    def run(self, agent: Runnable, text: str, max_steps: int) -> Outcome:
        """Runs the agent on one instruction and reports the outcome.

        Args:
            agent: RAI react runnable built with this runner's tools.
            text: Instruction in natural language.
            max_steps: Most graph steps (LLM calls plus tool rounds).

        Returns:
            How the run ended.
        """
        self.state.abort_requested = False
        # reset in place: the tools hold this object
        self.finish.success, self.finish.summary, self.step = None, "", 0
        self.finish.request_id = uuid4().hex
        last = self._stream(agent, text, max_steps)
        outcome = outcome_of(self.state.abort_requested, self.finish.success)
        message = self.finish.summary or last or "agent ended without an answer"
        self.log(f"Agent run {outcome.value}: {message}")
        self.report(Progress("Idle", self.step, self.step, outcome, message))
        return outcome

    def _stream(self, agent: Runnable, text: str, max_steps: int) -> str:
        # RAI's llm node appends to the message list in place and emits no update for it,
        # so the final answer is read from the list after the stream ended
        messages = [HumanMessage(text)]
        try:
            stream = agent.stream(
                {"messages": messages}, config={"recursion_limit": max_steps}, stream_mode="values"
            )
            for values in stream:
                messages = values["messages"]
                # stop at abort, and once finish was called (small models repeat it)
                if self.state.abort_requested or self.finish.success is not None:
                    break
        except GraphRecursionError:
            return f"gave up after {max_steps} steps"
        except LLM_ERRORS as error:
            return f"LLM failed: {error}"
        return str(messages[-1].content)


def outcome_of(aborted: bool, success: bool | None) -> Outcome:
    """Decides how a run ended.

    Args:
        aborted: True if cancel_mission or shutdown stopped the run.
        success: What the finish tool reported; None if it was never called.

    Returns:
        ABORTED, SUCCEEDED only with finish(success=True), otherwise FAILED.
    """
    if aborted:
        return Outcome.ABORTED
    return Outcome.SUCCEEDED if success else Outcome.FAILED
