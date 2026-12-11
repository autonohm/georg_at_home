"""Reachability of a palm target for one arm, with motor limits. Pure logic, no ROS.

- Code: why a target is (un)reachable (same numbers as georg_arm_msgs/Reach)
- Motors: names, limits and sign conventions of an arm's motors
- Solution: motor angles or the reason why not
- bounded_arm: pib-sdk kinematics of one arm, limited to what its motors can do
- solve: inverse kinematics (pib-sdk style solver) checked against the motor limits
- ik_target_mm: target in metres in the arm base frame -> millimetres in the IK model frame
"""

from dataclasses import dataclass
from enum import IntEnum
from typing import Protocol

import numpy as np
import pinocchio as pin
from pib_sdk.kinematics import (
    ChainKinematics,
    InverseKinematicsBehindBodyError,
    InverseKinematicsError,
    InverseKinematicsJointLimitError,
    InverseKinematicsWorkspaceError,
)
from pib_sdk.robot_model import ChainModel, get_arm_model

Vector = tuple[float, float, float]
Target = tuple[Vector, Vector | None]  # position [mm], optional roll/pitch/yaw [rad]


class Code(IntEnum):
    """Why a target is reachable or not."""

    REACHABLE = 0
    TOO_FAR = 1
    JOINT_LIMIT = 2
    BEHIND_BODY = 3
    NO_SOLUTION = 4


REASONS = {
    InverseKinematicsWorkspaceError: Code.TOO_FAR,
    InverseKinematicsJointLimitError: Code.JOINT_LIMIT,
    InverseKinematicsBehindBodyError: Code.BEHIND_BODY,
}


@dataclass(frozen=True)
class Motors:
    """The motors of one arm, in the joint order of the solver.

    Attributes:
        names: Motor names.
        limits: Lowest and highest motor angle per motor [rad].
        signs: Motor angle = sign * solver joint angle (+1 or -1).
    """

    names: tuple[str, ...]
    limits: tuple[tuple[float, float], ...]
    signs: tuple[float, ...]


@dataclass(frozen=True)
class Solution:
    """Answer for one target.

    Attributes:
        code: Reachable or the reason why not.
        message: Short explanation for people.
        motor_positions: Motor angles [rad] in the order of Motors.names, only if reachable.
    """

    code: Code
    message: str
    motor_positions: tuple[float, ...] = ()


class Kinematics(Protocol):  # pylint: disable=too-few-public-methods  # one-method protocol
    """Inverse kinematics of one arm, e.g. pib_sdk.kinematics.ArmKinematics."""

    def inverse(self, xyz: Vector, rpy_rad: Vector | None, initial_guess_rad: list | None):
        """Joint angles [rad] that put the palm at xyz [mm] (and rpy), or raise."""


def bounded_arm(side: str, motors: Motors) -> ChainKinematics:
    """pib-sdk kinematics of one arm whose joint limits are narrowed to the motor limits.

    The pib-sdk joint limits are wider than pib's motors (e.g. wrist +-180 deg, motor +-90 deg).
    With the motor limits its random restarts search where the motors can go: of 100 random
    reachable palm positions per arm, 92 instead of 40 were found.

    Args:
        side: "left" or "right".
        motors: Motor limits and signs of that arm, in the joint order of the pib-sdk.

    Returns:
        Forward and inverse kinematics of the arm (millimetres, radians).
    """
    chain = get_arm_model(side)
    joint_limits = [
        sorted((s * low, s * high)) for s, (low, high) in zip(motors.signs, motors.limits)
    ]
    lower, upper = np.array(joint_limits).T
    model = pin.Model(chain.model)
    model.lowerPositionLimit = np.maximum(model.lowerPositionLimit, lower)
    model.upperPositionLimit = np.minimum(model.upperPositionLimit, upper)
    return ChainKinematics(ChainModel(chain.definition, model, chain.tip_frame_id))


def solve(kinematics: Kinematics, target: Target, motors: Motors, guesses: list) -> Solution:
    """Finds motor angles for a palm target that stay inside the motor limits.

    The solver's own joint limits can be wider than the motors allow, so a solution outside the
    motor limits is tried again from the given initial guesses before it is rejected.

    Args:
        kinematics: Inverse kinematics of the arm.
        target: Palm position [mm] and optional roll/pitch/yaw [rad] in the solver's frame.
        motors: Motor names, limits and signs of the arm.
        guesses: Joint angle lists [rad] to start from after the first try.

    Returns:
        Motor angles if reachable, else the reason.
    """
    outside = ""
    for guess in [None, *guesses]:
        try:
            joints = kinematics.inverse(target[0], rpy_rad=target[1], initial_guess_rad=guess)
        except InverseKinematicsError as error:
            return Solution(REASONS.get(type(error), Code.NO_SOLUTION), str(error))
        positions = tuple(s * float(q) for s, q in zip(motors.signs, joints))
        outside = _outside(positions, motors)
        if not outside:
            return Solution(Code.REACHABLE, "reachable", positions)
    return Solution(Code.JOINT_LIMIT, outside)


def ik_target_mm(xyz_m: Vector, base_offset_m: Vector) -> Vector:
    """Converts a point of the arm base frame into the IK model frame.

    Args:
        xyz_m: Point in the arm base frame [m].
        base_offset_m: Position of the arm base frame origin in the IK model frame [m].

    Returns:
        The point in the IK model frame [mm].
    """
    return tuple((p + o) * 1000.0 for p, o in zip(xyz_m, base_offset_m))


def _outside(positions: tuple[float, ...], motors: Motors) -> str:
    for name, angle, (low, high) in zip(motors.names, positions, motors.limits):
        if not low <= angle <= high:
            return f"{name} would need {angle:.2f} rad, motor limit {low:.2f}..{high:.2f} rad"
    return ""
