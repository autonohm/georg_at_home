"""Task manager node: runs fixed missions or RAI agent instructions in a worker thread.

- TaskManagerNode: start/cancel/list_missions, set_mode, instruct (AgentMode); mission_status
- Heartbeat: publishes vel_locks/task_manager; twist_mux blocks Nav2 when it stops
- main: entry point; starts idle, SIGINT / SIGTERM stop the heartbeat and cancel running goals
"""

import asyncio
import signal
import threading
import time
from typing import Any, Callable

import rclpy
from georg_task_manager_msgs.msg import MissionStatus
from georg_task_manager_msgs.srv import CancelMission, ListMissions, StartMission
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool

from .agent_mode import AgentMode
from .agent_run import AgentRunner
from .georg import connect
from .mission_selector import MISSIONS, build_mission
from .task_manager import Outcome, Progress, TaskManager

HEARTBEAT_PERIOD_S = 0.2  # twist_mux lock timeout is 0.5 s (pkg_drive)
STOP_TIMEOUT_S = 3.0  # below the 5 s stop_grace_period of docker-compose.yaml
STATES = {
    None: MissionStatus.RUNNING,
    Outcome.SUCCEEDED: MissionStatus.SUCCEEDED,
    Outcome.FAILED: MissionStatus.FAILED,
    Outcome.ABORTED: MissionStatus.ABORTED,
}


class TaskManagerNode(Node):
    """Owns Georg's interfaces and runs one mission at a time, only when asked."""

    def __init__(self) -> None:
        """Creates Georg's interfaces, mission loop, agent mode, services, status, heartbeat."""
        super().__init__("task_manager")
        self.robot = connect(self)
        log = self.get_logger().info
        self.manager = TaskManager(self.robot, self.robot.state, self.on_progress, log)
        runner = AgentRunner(self.robot, self.robot.state, self.on_progress, log)
        self.agent_mode = AgentMode(self, runner, self.is_running, self.start_run)
        self.mission_id = ""
        self.mission_thread: threading.Thread | None = None
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.status_pub = self.create_publisher(MissionStatus, "mission_status", latched)
        self.heartbeat_pub = self.create_publisher(Bool, "vel_locks/task_manager", 10)
        self.create_service(StartMission, "start_mission", self.on_start_mission)
        self.create_service(CancelMission, "cancel_mission", self.on_cancel_mission)
        self.create_service(ListMissions, "list_missions", self.on_list_missions)
        self.heartbeat_timer = self.create_timer(HEARTBEAT_PERIOD_S, self.on_heartbeat_timer)

    def on_heartbeat_timer(self) -> None:
        """Publish an open lock; silence means the task manager is gone or hangs."""
        self.heartbeat_pub.publish(Bool(data=False))

    def on_start_mission(
        self, request: StartMission.Request, response: StartMission.Response
    ) -> StartMission.Response:
        """Starts a mission if none runs and the id is known.

        Args:
            request: Id of the mission (see list_missions).
            response: Response to fill.

        Returns:
            accepted, or the reason why not.
        """
        if self.agent_mode.mode != "missions":
            response.reason = f"mode is {self.agent_mode.mode}; call set_mode missions first"
            return response
        if self.is_running():
            response.reason = f"mission {self.mission_id} is running"
            return response
        tasks = build_mission(request.mission_id)
        if tasks is None:
            response.reason = f"unknown mission {request.mission_id!r}"
            return response
        self.start_run(request.mission_id, asyncio.run, self.manager.run(tasks))
        response.accepted = True
        return response

    def on_cancel_mission(
        self, request: CancelMission.Request, response: CancelMission.Response
    ) -> CancelMission.Response:
        """Asks the running mission to stop; running goals are cancelled by their tasks.

        Args:
            request: Id of the mission to cancel; empty = whatever runs.
            response: Response to fill.

        Returns:
            accepted, or the reason why not.
        """
        if not self.is_running():
            response.reason = "no mission running"
        elif request.mission_id and request.mission_id != self.mission_id:
            response.reason = f"mission {self.mission_id} is running, not {request.mission_id}"
        else:
            self.manager.request_abort()
            response.accepted = True
        return response

    def on_list_missions(
        self, _request: ListMissions.Request, response: ListMissions.Response
    ) -> ListMissions.Response:
        """Lists the missions that can be started.

        Args:
            response: Response to fill.

        Returns:
            Ids and display names.
        """
        response.mission_ids = list(MISSIONS)
        response.display_names = [label for label, _ in MISSIONS.values()]
        return response

    def on_progress(self, progress: Progress) -> None:
        """Publishes the mission state; called from the mission thread.

        Args:
            progress: Current task and step, or the outcome at the end.
        """
        self.publish_status(STATES[progress.outcome], progress)

    def publish_status(self, state: int, progress: Progress) -> None:
        """Publishes a MissionStatus.

        Args:
            state: MissionStatus state constant.
            progress: Task, step and message to report.
        """
        msg = MissionStatus(state=state, mission_id=self.mission_id, message=progress.message)
        msg.current_task, msg.step, msg.total_steps = progress.task, progress.step, progress.total
        msg.stamp = self.get_clock().now().to_msg()
        self.status_pub.publish(msg)

    def start_run(self, mission_id: str, target: Callable[..., Any], *args: Any) -> None:
        """Runs a mission or an agent run in the worker thread.

        Args:
            mission_id: Id reported on mission_status.
            target: Function the thread runs.
            *args: Its arguments.
        """
        self.mission_id = mission_id
        self.get_logger().info(f"Starting {mission_id}")
        self.mission_thread = threading.Thread(target=target, args=args, daemon=True)
        self.mission_thread.start()

    def is_running(self) -> bool:
        """Tells whether a mission thread is alive.

        Returns:
            True while a mission runs.
        """
        return self.mission_thread is not None and self.mission_thread.is_alive()

    def stop(self) -> None:
        """Stop the heartbeat and the mission, spinning so the goal cancel reaches Nav2.

        Without heartbeat twist_mux blocks Nav2 after 0.5 s even if the cancel gets lost.
        """
        self.get_logger().info("Stop requested: heartbeat off, aborting mission")
        self.heartbeat_timer.cancel()
        self.manager.request_abort()
        # wall time on purpose: with use_sim_time the node clock may no longer advance
        end = time.monotonic() + STOP_TIMEOUT_S
        while self.is_running():
            if time.monotonic() > end:
                self.get_logger().warning("Mission did not stop in time")
                return
            rclpy.spin_once(self, timeout_sec=0.05)


def main() -> None:
    """Spin idle until SIGINT / SIGTERM, then stop safely."""
    # Own handler instead of rclpy's (which shuts ROS down at once, so goals cannot be
    # cancelled) and instead of KeyboardInterrupt (raised inside rclpy's C++ calls it becomes
    # a RuntimeError and kills the node without cancelling, seen in the P3 gate).
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = TaskManagerNode()
    node.publish_status(MissionStatus.IDLE, Progress("Idle", 0, 0, message="waiting for start"))
    node.get_logger().info(f"Idle in mode {node.agent_mode.mode}: waiting for start")
    stop = threading.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, lambda *_: stop.set())
    while rclpy.ok() and not stop.is_set():
        rclpy.spin_once(node, timeout_sec=0.1)
    if stop.is_set() and rclpy.ok():
        node.stop()
        node.destroy_node()
        rclpy.shutdown()
