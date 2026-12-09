"""Run a single model node and release its ROS handles on shutdown."""

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node


def spin_node(node_type: type[Node]) -> None:
    """Spin a model node on the single-threaded executor.

    Args:
        node_type: Node class to instantiate without arguments.
    """
    # rclpy.init() is no context manager in Jazzy (returns None)
    rclpy.init()
    node = node_type()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
