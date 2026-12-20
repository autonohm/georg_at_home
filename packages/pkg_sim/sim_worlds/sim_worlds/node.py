"""Run a simulator node until Ctrl+C or docker stop.

- run_node: init, spin and clean shutdown of one node
"""

from collections.abc import Callable

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node


def run_node(factory: Callable[[], Node]) -> None:
    """Spin a simulator node and release its resources on shutdown.

    Args:
        factory: Node constructor.
    """
    rclpy.init()
    node = factory()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
