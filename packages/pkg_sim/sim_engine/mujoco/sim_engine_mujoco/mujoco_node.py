#!/usr/bin/env python3
"""Run the ROS simulator with the whole Georg in MuJoCo: drive, lidars, pib's motors, objects.

- GeorgMuJoCo: Sim2D's interfaces on MuJoCoWorld, plus the motor interfaces of pib-backend
  (service apply_joint_trajectory, joint_states in centidegrees), so fake_pib_motors is not needed,
  and the objects (sim/objects with their simulated pose, sim/set_object)
- the world is the map's physics_mjcf (SAGE-3D apartment) or else walls from the map polygons
"""

import json
from functools import cached_property
from pathlib import Path

import yaml
from datatypes.srv import ApplyJointTrajectory
from georg_sim_msgs.srv import SetObject
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import JointState
from vision_msgs.msg import Detection3DArray

import mujoco
from pib_model.mapping import MotorMapping
from sim_engine_mujoco.loose_objects import LooseObjects
from sim_engine_mujoco.mujoco_world import MuJoCoWorld
from sim_engine_mujoco.objects import ObjectRequest, furniture
from sim_engine_mujoco.objects_node import answer_set_object
from sim_engine_mujoco.robot_mjcf import motor_limits, robot_spec
from sim_engine_mujoco.sim2d_node import Sim2D
from sim_worlds.mjcf import world_mjcf
from sim_worlds.node import run_node
from sim_worlds.object_msgs import to_detections
from sim_worlds.pose import Pose
from sim_worlds.scene_object import scene_objects
from sim_worlds.world import World


class GeorgMuJoCo(Sim2D):
    """Simulate Georg's base, lidars and pib motors in MuJoCo."""

    def __init__(self) -> None:
        """Start the simulator, then the motor and object interfaces."""
        super().__init__()
        self.joint_pub = self.create_publisher(JointState, "joint_states", 10)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.objects_pub = self.create_publisher(Detection3DArray, "sim/objects", latched)
        self.create_service(ApplyJointTrajectory, "apply_joint_trajectory", self.on_apply)
        self.create_service(SetObject, "sim/set_object", self.on_set_object)
        self.create_timer(1.0 / self.declare_parameter("joint_states_hz", 10.0).value, self._joints)
        self.create_timer(1.0 / self.declare_parameter("objects_hz", 5.0).value, self._objects)

    @cached_property
    def robot(self) -> dict:
        """Read the robot model once (Sim2D builds the base before __init__ continues).

        Returns:
            urdf path, parsed mapping, motor limits and the start posture in motor radians.
        """
        folder = Path(self.declare_parameter("robot_model_dir", "/root/georg_robot_model").value)
        mapping = json.loads((folder / "mapping.json").read_text(encoding="utf-8"))
        limits = yaml.safe_load((folder / "pib_limits.yaml").read_text(encoding="utf-8"))
        poses = yaml.safe_load((folder / "pib_poses.yaml").read_text(encoding="utf-8"))["poses"]
        motors = MotorMapping(mapping)
        return {
            "urdf": str(folder / "georg_physics.urdf"),
            "mapping": mapping,
            "motors": motors,
            "limits": motor_limits(limits, motors.motor_names),
            # start in the drive pose like the fake motors: never with arms out (1.27 m wide)
            "posture": poses[self.declare_parameter("start_pose", "fahren").value],
        }

    def on_apply(
        self, request: ApplyJointTrajectory.Request, response: ApplyJointTrajectory.Response
    ) -> ApplyJointTrajectory.Response:
        """Command the last point of a trajectory, rejected as a whole for unknown motors.

        Args:
            request: Motor names and angles in radians (pib-backend's interface).
            response: Filled with successful.
        Returns:
            The response.
        """
        trajectory = request.joint_trajectory
        response.successful = False
        if trajectory.points:
            targets = zip(trajectory.joint_names, trajectory.points[-1].positions)
            unknown = self.base.set_motors(targets)
            response.successful = not unknown
            if unknown:
                self.get_logger().warn(f"Trajectory rejected, unknown motors: {unknown}")
        return response

    def on_set_object(
        self, request: SetObject.Request, response: SetObject.Response
    ) -> SetObject.Response:
        """Put, move or remove one object; loose objects are put down at rest, never removed.

        Args:
            request: Name, class (empty removes), furniture and position.
            response: Filled with success and message.
        Returns:
            The response.
        """
        return answer_set_object(request, response, self._apply_object, self.get_logger())

    def _make_base(self, path: Path, world: World, start: Pose) -> MuJoCoWorld:
        robot = self.robot
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        physics = doc.get("physics_mjcf")
        scene = (
            mujoco.MjSpec.from_file(physics)
            if physics
            else mujoco.MjSpec.from_string(world_mjcf(world))
        )
        spec = robot_spec(robot["urdf"], robot["mapping"], robot["limits"])
        base = MuJoCoWorld(spec, scene, start, robot["motors"])
        base.hold(robot["posture"])
        self.objects = LooseObjects(scene_objects(doc), furniture(doc), base.model, base.data)
        return base

    def _reset_base(self) -> None:
        self.base.reset()

    def _apply_object(self, wanted: ObjectRequest) -> None:
        self.objects.request(wanted)
        self._objects()

    def _objects(self) -> None:
        stamp = self.get_clock().now().to_msg()
        self.objects_pub.publish(to_detections(self.objects.current(), "map", stamp))

    def _joints(self) -> None:
        angles = self.base.motor_centideg()
        message = JointState(name=list(angles), position=list(angles.values()))
        message.header.stamp = self.get_clock().now().to_msg()
        self.joint_pub.publish(message)


def main() -> None:
    """Start the MuJoCo simulator with the whole Georg."""
    run_node(GeorgMuJoCo)


if __name__ == "__main__":
    main()
