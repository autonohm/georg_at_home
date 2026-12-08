#!/usr/bin/env python3
"""Run the ROS simulator with MuJoCo contacts, actuators and laser ranging."""

from georg_sim.core import Pose
from georg_sim.mujoco_base import MuJoCoBase
from georg_sim.sim2d_node import Sim2D, run_node
from georg_sim.world import World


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
