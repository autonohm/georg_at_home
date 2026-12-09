"""Task manager node: runs one mission from the mission selector in a worker thread.

- TaskManagerNode: starts the mission once, or stays idle without MISSION_ID and terminal
- Heartbeat: publishes vel_locks/task_manager; twist_mux blocks Nav2 when it stops
- main: entry point; SIGINT / SIGTERM stop the heartbeat and cancel running goals
"""

import asyncio
import os
import signal
import sys
import threading
import time

import rclpy
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool

from .Georg import Georg
from .mission_selector import select_mission
from .task_manager import TaskManager

HEARTBEAT_PERIOD_S = 0.2  # twist_mux lock timeout is 0.5 s (pkg_drive)
STOP_TIMEOUT_S = 3.0  # below the 5 s stop_grace_period of docker-compose.yaml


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
        self.heartbeat_timer = self.create_timer(HEARTBEAT_PERIOD_S, self.on_heartbeat_timer)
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

    def stop(self) -> None:
        """Stop the heartbeat and the mission, spinning so the goal cancel reaches Nav2.

        Without heartbeat twist_mux blocks Nav2 after 0.5 s even if the cancel gets lost.
        """
        self.get_logger().info("Stop requested: heartbeat off, aborting mission")
        self.heartbeat_timer.cancel()
        self.manager.request_abort()
        # wall time on purpose: with use_sim_time the node clock may no longer advance
        end = time.monotonic() + STOP_TIMEOUT_S
        while self.mission_thread is not None and self.mission_thread.is_alive():
            if time.monotonic() > end:
                self.get_logger().warning("Mission did not stop in time")
                return
            rclpy.spin_once(self, timeout_sec=0.05)


def can_select_mission() -> bool:
    """Tell whether a mission can be chosen without blocking.

    Returns:
        True if MISSION_ID is set or a terminal can ask for the mission.
    """
    return os.environ.get("MISSION_ID") is not None or sys.stdin.isatty()


def main() -> None:
    """Spin until the mission ends or SIGINT / SIGTERM arrives, then stop safely."""
    # Own handler instead of rclpy's (which shuts ROS down at once, so goals cannot be
    # cancelled) and instead of KeyboardInterrupt (raised inside rclpy's C++ calls it becomes
    # a RuntimeError and kills the node without cancelling, seen in the P3 gate).
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = TaskManagerNode()
    stop = threading.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, lambda *_: stop.set())
    while rclpy.ok() and not stop.is_set():
        rclpy.spin_once(node, timeout_sec=0.1)
    if stop.is_set() and rclpy.ok():
        node.stop()
        node.destroy_node()
        rclpy.shutdown()
