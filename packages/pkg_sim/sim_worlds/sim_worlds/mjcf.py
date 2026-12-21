"""MuJoCo model (MJCF) of Georg's base in a world built from a map YAML (P3, stage 2).

No MuJoCo import in here, so the XML can be checked without MuJoCo installed.

- every wall segment of the map becomes a box (0.05 m thick, 0.5 m high)
- the robot is a cylinder that moves in the plane: slide joints x/y and a hinge for yaw,
  each driven by a velocity actuator (a simple stand-in for the mecanum wheels)
- the floor only holds loose objects (the robot has no z joint)

- scene_mjcf: options and floor around the parts of any world
- world_mjcf: the world alone, the whole Georg (sim_engine_mujoco robot_mjcf) is attached to it
- build_mjcf: the world with the planar cylinder robot (sim2d, MuJoCo cameras)
"""

import math
from collections.abc import Iterable
from xml.sax.saxutils import quoteattr

from sim_worlds.world import Segment, World

WALL_THICKNESS = 0.05
WALL_HEIGHT = 0.5
OBJECT_COLLISION = (
    'contype="2" conaffinity="1"'  # loose objects: hit walls, furniture, Georg, not each other
)


def _wall(i: int, seg: Segment) -> str:
    (x1, y1), (x2, y2) = seg
    length = math.hypot(x2 - x1, y2 - y1)
    if length < 1e-6:
        return ""
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    yaw = math.atan2(y2 - y1, x2 - x1)
    return (
        f'<geom name="wall{i}" type="box" pos="{cx:.4f} {cy:.4f} {WALL_HEIGHT / 2}" '
        f'euler="0 0 {yaw:.6f}" size="{length / 2:.4f} {WALL_THICKNESS / 2} '
        f'{WALL_HEIGHT / 2}" rgba="0.6 0.6 0.65 1"/>'
    )


def scene_mjcf(static: str, bodies: str = "", assets: str = "", sections: str = "") -> str:
    """Wrap world parts into the MJCF frame every world shares: options and floor.

    The floor holds up loose objects only: Georg moves in the plane (contype 1), objects have
    contype 2 (OBJECT_COLLISION), the floor 2.

    Args:
        static: Geoms fixed to the world (walls, furniture).
        bodies: Moving bodies.
        assets: Content of the asset section (meshes).
        sections: Sections after the worldbody (actuators, keyframes).
    Returns:
        MJCF XML.
    """
    name = quoteattr("georg")
    return f"""<mujoco model={name}>
  <compiler angle="radian"/>
  <!-- implicitfast: stiff velocity actuators on light dofs (Georg's yaw) stay stable at 2 ms -->
  <option timestep="0.002" gravity="0 0 -9.81" integrator="implicitfast"/>
  <default>
    <geom friction="0.5 0.005 0.0001"/>
  </default>
  <asset>{assets}</asset>
  <worldbody>
    <geom name="floor" type="plane" size="20 20 0.1" contype="2" conaffinity="2"
          rgba="0.9 0.9 0.9 1"/>
    {static}
{bodies}  </worldbody>{sections}
</mujoco>
"""


def world_mjcf(world: World, segments: Iterable[Segment] | None = None, robot: str = "") -> str:
    """Build the MJCF scene of a world: floor and one box per wall segment.

    Args:
        world: Map geometry in metres.
        segments: Optional wall segments in metres, instead of the map's.
        robot: MJCF put after the walls (bodies, then actuator/keyframe sections).
    Returns:
        MJCF XML.
    """
    boxes = (_wall(i, s) for i, s in enumerate(segments or world.segments))
    walls = "\n    ".join(w for w in boxes if w)
    bodies, _, sections = robot.partition("</worldbody>")
    return scene_mjcf(walls, bodies, sections=sections)


def build_mjcf(
    world: World,
    start: tuple[float, float, float] = (1.0, 0.1, 0.0),
    radius: float = 0.2,
    segments: Iterable[Segment] | None = None,
) -> str:
    """Build the MJCF scene for a planar mobile robot.

    Args:
        world: Map geometry in metres.
        start: Initial x, y in metres and yaw in radians.
        radius: Robot footprint radius in metres.
        segments: Optional wall segments in metres.
    Returns:
        MJCF XML including the start keyframe and velocity actuators.
    """
    x, y, yaw = start
    robot = f"""    <body name="base" pos="0 0 0.15">
      <joint name="x" type="slide" axis="1 0 0" ref="0" damping="1"/>
      <joint name="y" type="slide" axis="0 1 0" ref="0" damping="1"/>
      <joint name="yaw" type="hinge" axis="0 0 1" damping="1"/>
      <geom name="base" type="cylinder" size="{radius} 0.15" mass="25" rgba="0.2 0.4 0.8 1"/>
      <site name="lidar" pos="0 0 0.1"/>
    </body>
</worldbody>
  <actuator>
    <velocity name="vx" joint="x" kv="400" ctrlrange="-2 2"/>
    <velocity name="vy" joint="y" kv="400" ctrlrange="-2 2"/>
    <velocity name="wz" joint="yaw" kv="60" ctrlrange="-4 4"/>
  </actuator>
  <keyframe>
    <key name="start" qpos="{x} {y} {yaw}"/>
  </keyframe>"""
    return world_mjcf(world, segments, robot)
