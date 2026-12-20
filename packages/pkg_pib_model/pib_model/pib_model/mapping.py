"""Motor angles of pib-backend <-> joint angles of the pib URDF (mapping.json of pib-3d).

pib-backend publishes /joint_states with motor names and positions in centidegrees. The URDF
needs its own joint names in radians. The formula is the one of Cerebra's robot view
(@pib/robot-view): urdf_deg = motor_deg * gearRatio * direction - zeroOffsetDeg, coupled
joints follow their driven joint times `factor`, passive joints stay at 0.

- MotorMapping: motor centidegrees <-> URDF joint radians
- MotorTargets: targets of the fake motors, a trajectory with an unknown motor moves none
- MotorPositions: latest motor positions, none before the first motor message
"""

import math
from collections.abc import Iterable


class MotorMapping:
    """Conversion based on mapping.json."""

    def __init__(self, mapping: dict) -> None:
        """mapping: parsed mapping.json (dict with 'joints')."""
        self.joints = mapping["joints"]
        self.driven = {
            j["motor"]: j for j in self.joints if j["class"] == "driven" and j.get("motor")
        }

    @property
    def motor_names(self) -> list[str]:
        """List the motors that move a joint.

        Returns:
            Sorted motor names.
        """
        return sorted(self.driven)

    def joint_names(self) -> list[str]:
        """List joints in mapping order.

        Returns:
            Driven, coupled and passive joint names.
        """
        return [j["urdfJoint"] for j in self.joints]

    def motor_to_joint_rad(self, motor: str, centideg: float) -> float:
        """Convert a motor position to a joint angle.

        Args:
            motor: Motor name in the mapping.
            centideg: Motor position in centidegrees.

        Returns:
            Joint angle in radians.
        """
        j = self.driven[motor]
        deg = centideg / 100.0 * (j.get("gearRatio") or 1.0) * (j.get("direction") or 1) - (
            j.get("zeroOffsetDeg") or 0.0
        )
        return math.radians(deg)

    def joint_rad_to_motor_centideg(self, motor: str, rad: float) -> float:
        """Convert a joint angle to a motor position.

        Args:
            motor: Motor name in the mapping.
            rad: Joint angle in radians.

        Returns:
            Motor position in centidegrees.
        """
        j = self.driven[motor]
        deg = (
            (math.degrees(rad) + (j.get("zeroOffsetDeg") or 0.0))
            * (j.get("direction") or 1)
            / (j.get("gearRatio") or 1.0)
        )
        return deg * 100.0

    def joint_positions(self, motor_centideg: dict[str, float]) -> dict[str, float]:
        """Resolve all joint angles from motor positions.

        Args:
            motor_centideg: Positions in centidegrees, keyed by motor name.

        Returns:
            Angles in radians, keyed by URDF joint name.
        """
        out = {j["urdfJoint"]: 0.0 for j in self.joints}
        for motor, value in motor_centideg.items():
            if motor in self.driven:
                out[self.driven[motor]["urdfJoint"]] = self.motor_to_joint_rad(motor, value)
        # coupled joints: follow the leading joint (chains are resolved step by step)
        for _ in range(len(self.joints)):
            if not self._update_coupled_joints(out):
                break
        return out

    def _update_coupled_joints(self, angles: dict[str, float]) -> bool:
        changed = False
        for joint in self.joints:
            coupling = joint.get("coupling")
            if joint["class"] != "coupled" or not coupling:
                continue
            name = joint["urdfJoint"]
            angle = angles.get(coupling["follows"], 0.0) * coupling.get("factor", 1.0)
            changed |= angles[name] != angle
            angles[name] = angle
        return changed


class MotorTargets:
    """Target positions of simulated motors in centidegrees."""

    def __init__(self, motor_names: Iterable[str]) -> None:
        """Start every motor at 0.

        Args:
            motor_names: Motors that exist.
        """
        self.centideg = dict.fromkeys(motor_names, 0.0)

    def set(self, targets: Iterable[tuple[str, float]]) -> list[str]:
        """Take all targets, or none if one names an unknown motor.

        Args:
            targets: Motor name and target angle in radians (motor angle, as pib-backend).

        Returns:
            Unknown motor names; empty when the targets were taken.
        """
        targets = list(targets)
        unknown = [name for name, _ in targets if name not in self.centideg]
        if not unknown:
            self.centideg.update((n, math.degrees(float(r)) * 100.0) for n, r in targets)
        return unknown


class MotorPositions:
    """Latest reported motor positions."""

    def __init__(self, mapping: MotorMapping) -> None:
        """Start without motor data.

        Args:
            mapping: Conversion to URDF joints.
        """
        self.mapping = mapping
        self.motors: dict[str, float] | None = None

    def update(self, names: Iterable[str], centideg: Iterable[float]) -> None:
        """Store reported motor positions; unknown motors are skipped.

        Args:
            names: Motor names of the message.
            centideg: Positions in centidegrees, same order.
        """
        if self.motors is None:
            self.motors = dict.fromkeys(self.mapping.motor_names, 0.0)
        for name, value in zip(names, centideg):
            if name in self.motors:
                self.motors[name] = value

    def joint_positions(self) -> dict[str, float] | None:
        """Resolve URDF joint angles.

        Returns:
            Angles in radians keyed by URDF joint, or None before the first motor message.
        """
        return None if self.motors is None else self.mapping.joint_positions(self.motors)
