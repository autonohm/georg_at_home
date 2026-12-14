"""Spin the task manager and let active goals cancel on shutdown."""

import signal
import threading

import rclpy
from georg_task_manager_msgs.msg import MissionStatus
from rclpy.signals import SignalHandlerOptions

from .task_manager_node import TaskManagerNode


def main() -> None:
    """Spin idle until SIGINT / SIGTERM, then stop safely."""
    # Own handler instead of rclpy's (which shuts ROS down at once, so goals cannot be
    # cancelled) and instead of KeyboardInterrupt (raised inside rclpy's C++ calls it becomes
    # a RuntimeError and kills the node without cancelling, seen in the P3 gate).
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = TaskManagerNode()
    node.status_pub.publish(
        MissionStatus(
            state=MissionStatus.IDLE,
            current_task="Idle",
            stamp=node.get_clock().now().to_msg(),
            message="waiting for start",
        )
    )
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
