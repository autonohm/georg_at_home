"""Objects of the simulated world, the loose ones with their pose in the physics. No ROS in here.

A loose object is a free body named like the object, its origin at the foot of its box
(sim_worlds.sage_world); the map's other objects keep the pose they were put at. A moved body
is lifted onto whatever already stands where it is put.

- LooseObjects: the current objects; puts, moves and removes them on request
"""

from dataclasses import replace

import numpy as np

import mujoco
from sim_engine_mujoco.objects import Furniture, ObjectRequest, place_object
from sim_worlds.scene_object import SceneObject

RESTING_DEPTH_M = 0.005  # contact depth of an object at rest
LIFT_STEPS = 20  # a stack of things is climbed one per step


class LooseObjects:
    """The objects of a world, read from the physics where they are bodies."""

    def __init__(
        self,
        objects: list[SceneObject],
        tops: dict[str, Furniture],
        model: mujoco.MjModel,
        data: mujoco.MjData,
    ) -> None:
        """Find the bodies of the loose objects.

        Args:
            objects: The world's objects (map scene_objects).
            tops: Furniture objects can be put on.
            model: Compiled world.
            data: Its state, changed by the simulation.
        """
        self.objects, self.tops, self.model, self.data = objects, tops, model, data
        self.sizes = {
            obj.name: obj.size
            for obj in objects
            if mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, obj.name) >= 0
        }

    def current(self) -> list[SceneObject]:
        """List the objects, loose ones at their simulated pose.

        Returns:
            Objects with box centre and orientation in the map frame.
        """
        return [self._simulated(obj) if obj.name in self.sizes else obj for obj in self.objects]

    def request(self, request: ObjectRequest) -> None:
        """Put, move or remove one object; a loose one is put down at rest.

        Args:
            request: What to do.
        Raises:
            ValueError: The request is refused (see place_object), or removes a loose object.
        """
        if request.name in self.sizes and not request.class_id:
            raise ValueError(f"{request.name} is a body of the physics world, it can only move")
        self.objects = place_object(self.objects, request, self.tops)
        if request.name not in self.sizes:
            return
        placed = self.objects[-1]
        joint = self.model.joint(request.name)
        foot = (placed.x, placed.y, placed.z - placed.size[2] / 2)
        address, dof = joint.qposadr[0], joint.dofadr[0]
        self.data.qpos[address : address + 7] = (*foot, 1.0, 0.0, 0.0, 0.0)
        self.data.qvel[dof : dof + 6] = 0.0
        mujoco.mj_forward(self.model, self.data)
        self._lift_out(self.model.body(request.name).id, address + 2)

    def _lift_out(self, body: int, z_address: int) -> None:
        # onto whatever stands there (a book on the table): inside it, the contact shoots it off
        for _ in range(LIFT_STEPS):
            depth = max((-c.dist for c in self.data.contact[: self.data.ncon]
                         if body in self.model.geom_bodyid[[c.geom1, c.geom2]]), default=0.0)  # fmt: skip
            if depth <= RESTING_DEPTH_M:
                return
            self.data.qpos[z_address] += depth
            mujoco.mj_forward(self.model, self.data)

    def _simulated(self, obj: SceneObject) -> SceneObject:
        body = self.model.body(obj.name).id
        rotation = self.data.xmat[body].reshape(3, 3)
        size = self.sizes[obj.name]
        centre = self.data.xpos[body] + rotation @ np.array([0.0, 0.0, size[2] / 2])
        w, x, y, z = (float(v) for v in self.data.xquat[body])
        return replace(obj, x=float(centre[0]), y=float(centre[1]), z=float(centre[2]),
                       size=size, orientation=(x, y, z, w))  # fmt: skip
