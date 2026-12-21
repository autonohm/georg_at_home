"""The whole Georg as a MuJoCo model, from georg_physics.urdf and pib's mapping.json.

- robot_spec: planar base drive, one position actuator per motor, coupled finger joints
- motor_limits: motor ranges from pib_limits.yaml (motor angles in radians)
Self-collision is on; body pairs that already touch in the zero pose are excluded.
"""

import math

import mujoco
from pib_model.mapping import MotorMapping

# joint, actuator, type, axis: the names sim2d's MuJoCo base uses
BASE_JOINTS = (("x", "vx", mujoco.mjtJoint.mjJNT_SLIDE, (1, 0, 0)),
               ("y", "vy", mujoco.mjtJoint.mjJNT_SLIDE, (0, 1, 0)),
               ("yaw", "wz", mujoco.mjtJoint.mjJNT_HINGE, (0, 0, 1)))  # fmt: skip
BASE_KV = 2000.0  # N/(m/s): the base follows the command in ~20 ms, as the drive controller
BASE_FORCE_N = 300.0
MOTOR_KP = 100.0  # Nm/rad; stiff like a servo, gravity sag ~2 deg (kp 20 of the spike: 8 deg)
MOTOR_KV = 2.0
MOTOR_TORQUE_NM = 8.0  # holds the 3.25 kg arm of pib-3d stretched out (lever ~0.25 m)
ARMATURE = 0.01  # rotor inertia; without it the light finger links make the step unstable
JOINT_DAMPING = 0.2
ROBOT_GROUP = 3  # geom group of Georg: lidar rays skip it


def robot_spec(
    urdf_path: str, mapping: dict, limits: dict[str, tuple[float, float]]
) -> mujoco.MjSpec:
    """Build Georg for MuJoCo.

    Args:
        urdf_path: georg_physics.urdf (pkg_pib_model, volume georg_robot_model).
        mapping: Parsed mapping.json of pib (motor -> URDF joint, couplings).
        limits: Motor range per motor name, motor angles in radians.
    Returns:
        Spec with joints x, y, yaw and velocity actuators vx, vy, wz on base_footprint,
        a position actuator named like each motor and one joint equality per coupled joint.
    """
    spec = mujoco.MjSpec.from_file(urdf_path)
    spec.compiler.fusestatic = False
    _add_base_drive(spec, spec.worldbody.first_body())
    for joint in spec.joints:
        if joint.type == mujoco.mjtJoint.mjJNT_HINGE and joint.name != "yaw":
            joint.armature = ARMATURE
            joint.damping[0] = JOINT_DAMPING
    motors = MotorMapping(mapping)
    for motor in motors.motor_names:
        low, high = sorted(
            motors.motor_to_joint_rad(motor, math.degrees(a) * 100.0) for a in limits[motor]
        )
        _add_motor(spec, motor, motors.driven[motor]["urdfJoint"], (low, high))
    for joint in mapping["joints"]:
        if joint["class"] == "coupled":
            _add_coupling(spec, joint["urdfJoint"], joint.get("coupling"))
    for geom in spec.geoms:
        geom.group = ROBOT_GROUP
    for first, second in _touching_pairs(spec):
        spec.add_exclude(bodyname1=first, bodyname2=second)
    return spec


def motor_limits(limits_yaml: dict, motors: list[str]) -> dict[str, tuple[float, float]]:
    """Resolve the motor ranges of pib_limits.yaml.

    Args:
        limits_yaml: Parsed pib_limits.yaml (default_min, default_max, motors).
        motors: Motor names that need a range.
    Returns:
        Range per motor in radians; motors not listed get the defaults.
    """
    default = (limits_yaml["default_min"], limits_yaml["default_max"])
    listed = limits_yaml.get("motors") or {}
    return {motor: tuple(listed.get(motor, default)) for motor in motors}


def _add_base_drive(spec: mujoco.MjSpec, base: mujoco.MjsBody) -> None:
    for name, actuator_name, kind, axis in BASE_JOINTS:
        base.add_joint(name=name, type=kind, axis=axis)
        actuator = spec.add_actuator(name=actuator_name, target=name)
        actuator.trntype = mujoco.mjtTrn.mjTRN_JOINT
        actuator.set_to_velocity(kv=BASE_KV)
        actuator.forcelimited = mujoco.mjtLimited.mjLIMITED_TRUE
        actuator.forcerange = (-BASE_FORCE_N, BASE_FORCE_N)


def _add_motor(
    spec: mujoco.MjSpec, motor: str, joint: str, joint_range: tuple[float, float]
) -> None:
    actuator = spec.add_actuator(name=motor, target=joint)
    actuator.trntype = mujoco.mjtTrn.mjTRN_JOINT
    actuator.set_to_position(kp=MOTOR_KP, kv=MOTOR_KV)
    actuator.ctrllimited = mujoco.mjtLimited.mjLIMITED_TRUE
    actuator.ctrlrange = joint_range
    actuator.forcelimited = mujoco.mjtLimited.mjLIMITED_TRUE
    actuator.forcerange = (-MOTOR_TORQUE_NM, MOTOR_TORQUE_NM)
    # the URDF's effort="1" is a placeholder; as a joint limit it would cap the motor at 1 Nm
    spec.joint(joint).actfrclimited = mujoco.mjtLimited.mjLIMITED_FALSE


def _add_coupling(spec: mujoco.MjSpec, joint: str, coupling: dict | None) -> None:
    # joint = factor * leading joint; without a coupling the joint stays at 0 (as the display)
    equality = spec.add_equality(type=mujoco.mjtEq.mjEQ_JOINT, objtype=mujoco.mjtObj.mjOBJ_JOINT)
    equality.name1 = joint
    if coupling:
        equality.name2 = coupling["follows"]
        equality.data[1] = coupling.get("factor", 1.0)


def _touching_pairs(spec: mujoco.MjSpec) -> set[tuple[str, str]]:
    model = spec.compile()
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    pairs = set()
    for contact in data.contact[: data.ncon]:
        first, second = (
            model.body(model.geom_bodyid[g]).name for g in (contact.geom1, contact.geom2)
        )
        pairs.add(tuple(sorted((first, second))))
    return pairs
