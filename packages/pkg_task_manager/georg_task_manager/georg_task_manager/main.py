"""Task manager node: runs one mission from the mission selector in a worker thread.

- TaskManagerNode: starts the mission once, or stays idle without MISSION_ID and terminal
- Heartbeat: publishes vel_locks/task_manager; twist_mux blocks Nav2 when it stops
- main: entry point; Ctrl+C / SIGINT aborts the mission so running goals are cancelled
"""

import asyncio
import os
import sys
import threading

import rclpy
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool

from .Georg import Georg
from .mission_selector import select_mission
from .task_manager import TaskManager

HEARTBEAT_PERIOD_S = 0.2  # twist_mux lock timeout is 0.5 s (pkg_drive)


class TaskManagerNode(Node):
    """Node that owns Georg's interfaces and runs one mission."""

    def __init__(self):

        super().__init__("task_manager")

        self.started = False
        self.shutdown_requested = False
        self.mission_thread = None

        self.robot = Georg(self)

        self.manager = TaskManager(
            self.robot, self.robot.state, self.robot.taskmanager_current_task_pub
        )

        self.heartbeat_pub = self.create_publisher(Bool, "vel_locks/task_manager", 10)
        self.create_timer(HEARTBEAT_PERIOD_S, self.on_heartbeat_timer)
        self.create_timer(0.5, self.start_once)

    def on_heartbeat_timer(self) -> None:
        """Publish an open lock; silence means the task manager is gone or hangs."""
        self.heartbeat_pub.publish(Bool(data=False))

    def start_once(self) -> None:
        """Start the selected mission once; stay idle if nobody can select one."""
        if self.started:
            return

        self.started = True

        if not can_select_mission():
            # in a container without terminal, input() would fail and end the node
            self.get_logger().info("No MISSION_ID and no terminal: idle, no mission started")
            return

        mission = select_mission()

        if mission is None:
            self.get_logger().info("Exiting...")

            rclpy.shutdown()
            return

        self.get_logger().info("Starting mission...")

        self.start_mission_thread(mission)

    def start_mission_thread(self, mission: list) -> None:
        """Run the mission tasks in a worker thread with its own asyncio loop.

        Args:
            mission: Task list from the mission selector.
        """

        def runner():

            try:
                asyncio.run(self.manager.run(mission))
            except asyncio.CancelledError:
                pass

            self.shutdown_requested = True

        self.mission_thread = threading.Thread(target=runner, daemon=True)
        self.mission_thread.start()

        self.create_timer(0.1, self.check_shutdown)

    def check_shutdown(self) -> None:
        """Shut ROS down after the mission thread has ended."""
        if self.shutdown_requested:
            self.destroy_node()

            if rclpy.ok():
                rclpy.shutdown()

    def request_abort(self) -> None:
        """Ask the running mission to stop before its next step."""
        self.manager.request_abort()


def can_select_mission() -> bool:
    """Tell whether a mission can be chosen without blocking.

    Returns:
        True if MISSION_ID is set or a terminal can ask for the mission.
    """
    return os.environ.get("MISSION_ID") is not None or sys.stdin.isatty()


def main() -> None:
    """Run the node until the mission ends or Ctrl+C / SIGINT arrives."""
    # No rclpy signal handler: by default it shuts ROS down on Ctrl+C before the mission can
    # cancel its running goals (e.g. a Nav2 goal, which would keep driving). Ctrl+C now raises
    # KeyboardInterrupt below, the mission aborts and cancels, then ROS is shut down.
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)

    node = TaskManagerNode()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        print("\n[CTRL+C] Abort requested - waiting for mission to stop...")

        node.request_abort()

        if node.mission_thread is not None:
            try:
                node.mission_thread.join(timeout=5.0)
            except KeyboardInterrupt:
                print(
                    "\n[CTRL+C] Second interrupt received - forcing shutdown "
                    "without waiting further."
                )

            if node.mission_thread.is_alive():
                print("[WARNING] Mission thread did not stop in time - forcing shutdown anyway")

    finally:
        if rclpy.ok():
            node.destroy_node()

            rclpy.shutdown()
