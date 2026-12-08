"""Runs one node until Ctrl+C or SIGINT (docker stop) and shuts ROS down cleanly.

- spin_until_shutdown: creates the node, spins it, cleans up
"""

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node


def spin_until_shutdown(node_type: type[Node]) -> None:
    """Creates and spins a node; on Ctrl+C or SIGINT it is destroyed and ROS shut down.

    Args:
        node_type: Node class to create; its constructor takes no arguments.
    """
    rclpy.init()
    node = node_type()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
