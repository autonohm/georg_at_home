"""Agent mode of the task manager: settings from ROS parameters, the RAI agent, mode switching.

- AGENT_MISSION_ID: mission id of agent runs on mission_status
- AgentMode: services set_mode and instruct; current mode, the agent and its runner
- make_agent: RAI react agent with Ollama, the tools and the whoami prompt
"""

from pathlib import Path
from typing import Callable

import yaml
from georg_task_manager_msgs.srv import Instruct, SetMode
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langchain_ollama import ChatOllama
from rai.agents.langchain.core import create_react_runnable
from rclpy.node import Node

from .agent_places import Known, furniture_centres, places_from_world
from .agent_prompt import whoami
from .agent_run import AgentRunner
from .agent_tools import GESTURES, TOOL_INTERFACES, AgentTools, check_interfaces

AGENT_MISSION_ID = "agent"
MODES = ("missions", "agent")


class AgentMode:
    """Mode of the task manager and the agent that serves instruct."""

    def __init__(
        self,
        node: Node,
        runner: AgentRunner,
        is_running: Callable[[], bool],
        start_run: Callable[..., None],
        known: Known,
    ) -> None:
        """Reads the parameters, builds the agent and creates the services on the node.

        Args:
            node: Task manager node with the parameters.
            runner: Runs the agent's tasks on Georg.
            is_running: Tells whether a mission or agent run is active.
            start_run: Starts (mission_id, function, *args) in the node's worker thread.
            known: Places and object classes from the configured world.

        Raises:
            ValueError: If the start mode is unknown or a tool uses a forbidden interface.
        """
        param = node.declare_parameter
        self.mode = param("mode", "missions").value
        if self.mode not in MODES:
            raise ValueError(f"unknown mode {self.mode!r}, expected one of {MODES}")
        self.max_steps = param("agent_max_steps", 30).value
        check_interfaces(
            [name for names in TOOL_INTERFACES.values() for name in names],
            param("agent_writable", [""]).value,
            param("agent_forbidden", [""]).value,
        )
        llm = ChatOllama(
            model=param("llm_model", "qwen3:8b").value,
            base_url=param("ollama_url", "http://host.docker.internal:11434").value,
            temperature=0.0,
            reasoning=param("llm_reasoning", False).value,
            client_kwargs={"timeout": param("llm_timeout_s", 120.0).value},
        )
        self.runner = runner
        self.agent = make_agent(llm, known, runner, runner.mission_tool)
        self.is_running = is_running
        self.start_run = start_run
        node.create_service(SetMode, "set_mode", self.on_set_mode)
        node.create_service(Instruct, "instruct", self.on_instruct)

    def on_set_mode(self, request: SetMode.Request, response: SetMode.Response) -> SetMode.Response:
        """Switches between fixed missions and the agent while nothing runs.

        Args:
            request: "missions" or "agent".
            response: Response to fill.

        Returns:
            accepted or the reason, and the mode after the call.
        """
        response.reason = self.switch(request.mode, self.is_running())
        response.accepted = not response.reason
        response.mode = self.mode
        return response

    def on_instruct(
        self, request: Instruct.Request, response: Instruct.Response
    ) -> Instruct.Response:
        """Starts an agent run on the instruction (mode agent only).

        Args:
            request: Instruction in natural language.
            response: Response to fill.

        Returns:
            accepted, or the reason why not.
        """
        response.reason = self.refuse_instruction(request.text, self.is_running())
        if response.reason:
            return response
        self.start_run(AGENT_MISSION_ID, self.runner.run, self.agent, request.text, self.max_steps)
        response.accepted = True
        return response

    def switch(self, mode: str, busy: bool) -> str:
        """Switches the mode unless something runs.

        Args:
            mode: Requested mode.
            busy: True while a mission or agent run is active.

        Returns:
            Why the change is refused; empty if the mode is now set.
        """
        if mode not in MODES:
            return f"unknown mode {mode!r}, expected one of {MODES}"
        if busy:
            return "a mission or agent run is active"
        self.mode = mode
        return ""

    def refuse_instruction(self, text: str, busy: bool) -> str:
        """Checks an instruction.

        Args:
            text: Instruction in natural language.
            busy: True while a mission or agent run is active.

        Returns:
            Why it is refused; empty if the agent may start.
        """
        if self.mode != "agent":
            return f"mode is {self.mode}; call set_mode agent first"
        if busy:
            return "a mission or agent run is active"
        return "" if text.strip() else "empty instruction"


def read_known(node: Node) -> Known:
    """Load the configured world and object classes for RAI and mission tasks.

    Args:
        node: Node declaring the world and class parameters.

    Returns:
        Known places, furniture and object classes.
    """
    world_file = Path(node.declare_parameter("world_file", "/maps/Arena.yaml").value)
    world = yaml.safe_load(world_file.read_text(encoding="utf-8"))
    classes = tuple(node.declare_parameter("object_classes", [""]).value)
    places = places_from_world(world)
    return Known(places, classes, furniture_centres(world, places))


def make_agent(
    llm: ChatOllama, known: Known, runner: AgentRunner, mission_tool: BaseTool | None = None
) -> Runnable:
    """Builds the RAI react agent.

    Args:
        llm: Chat model that supports tool calls.
        known: Places Georg can drive to and the object classes.
        runner: Runs the tasks of the tools; its finish object gets the result.
        mission_tool: Optional tool for operator-approved XML missions.

    Returns:
        The runnable agent.
    """
    tools = AgentTools(runner.run_task, runner.state, known, runner.finish).tools()
    if mission_tool is not None:
        tools.append(mission_tool)
    return create_react_runnable(llm, tools, whoami(known, GESTURES))
