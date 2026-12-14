"""Converts geometry_msgs/Twist to and from core.Velocity.

- to_velocity: Twist → six floats
- to_twist: six floats → Twist
"""

from geometry_msgs.msg import Twist, Vector3

from drive.core import Velocity


def to_velocity(msg: Twist) -> Velocity:
    """Reads the six axes of a Twist.

    Args:
        msg: Velocity command (m/s, rad/s).

    Returns:
        Linear x, y, z and angular x, y, z.
    """
    lin, ang = msg.linear, msg.angular
    return (lin.x, lin.y, lin.z, ang.x, ang.y, ang.z)


def to_twist(velocity: Velocity) -> Twist:
    """Builds a Twist from six axes.

    Args:
        velocity: Linear x, y, z and angular x, y, z (m/s, rad/s).

    Returns:
        The Twist message.
    """
    return Twist(
        linear=Vector3(x=velocity[0], y=velocity[1], z=velocity[2]),
        angular=Vector3(x=velocity[3], y=velocity[4], z=velocity[5]),
    )
