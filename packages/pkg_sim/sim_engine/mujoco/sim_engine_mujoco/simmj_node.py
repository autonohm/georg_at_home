#!/usr/bin/env python3
"""Run the ROS simulator with MuJoCo contacts, actuators and laser ranging."""

from sim_engine_mujoco.mujoco_base import MuJoCoBase
from sim_engine_mujoco.sim2d_node import Sim2D
from sim_worlds.node import run_node
from sim_worlds.pose import Pose
from sim_worlds.world import World


class SimMuJoCo(Sim2D):
    """Use MuJoCo for the same drive, odometry and lidar interfaces as Sim2D."""

    def _make_base(self, world: World, start: Pose) -> MuJoCoBase:
        return MuJoCoBase(world, start, self.radius, self.viewer)

    def _reset_base(self) -> None:
        self.base.reset()


def main() -> None:
    """Start the MuJoCo simulator."""
    run_node(SimMuJoCo)


if __name__ == "__main__":
    main()
