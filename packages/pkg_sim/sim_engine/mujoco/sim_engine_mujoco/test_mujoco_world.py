import json
import math
import os
from importlib import import_module

import pytest
import yaml

from sim_worlds.mjcf import OBJECT_COLLISION, build_mjcf, scene_mjcf, world_mjcf
from sim_worlds.pose import Pose
from sim_worlds.world import World

mujoco = pytest.importorskip("mujoco")
np = pytest.importorskip("numpy")
ROBOT = os.environ.get("GEORG_ROBOT_MODEL")  # volume georg_robot_model (pkg_pib_model)
need_robot = pytest.mark.skipif(not ROBOT, reason="set GEORG_ROBOT_MODEL to georg_robot_model")

MAP = os.path.join(
    os.path.dirname(__file__), "..", "..", "..", "..", "pkg_slam", "maps", "Nav_Test.yaml"
)


@pytest.fixture(name="model_and_data")
def model_fixture():
    world = World.from_yaml(MAP)
    model = mujoco.MjModel.from_xml_string(build_mjcf(world, (1.0, 0.1, 0.0), 0.2))
    data = mujoco.MjData(model)
    mujoco.mj_resetDataKeyframe(model, data, 0)
    mujoco.mj_forward(model, data)
    return world, model, data


def _drive(model, data, velocity, seconds):
    data.ctrl[:] = velocity
    for _ in range(int(seconds / model.opt.timestep)):
        mujoco.mj_step(model, data)


def test_model_has_walls_and_starts_at_the_start_pose(model_and_data):
    world, model, data = model_and_data
    assert model.ngeom >= len(world.segments)
    assert data.qpos[:3] == pytest.approx([1.0, 0.1, 0.0])


def test_robot_drives_and_is_stopped_by_a_wall(model_and_data):
    world, model, data = model_and_data
    _drive(model, data, (0.3, 0.0, 0.0), 1.0)
    assert 0.2 < data.qpos[0] - 1.0 < 0.4  # it drives
    _drive(model, data, (0.0, 1.0, 0.0), 6.0)  # towards TV / Wall1 at y >= 1.44
    assert data.qpos[1] < 1.44 - 0.2 + 0.03  # radius 0.2, walls are solid
    assert world.is_free((data.qpos[0], data.qpos[1]))


def test_mujoco_laser_matches_the_2d_laser(model_and_data):
    world, model, data = model_and_data
    mujoco.mj_resetDataKeyframe(model, data, 0)
    mujoco.mj_forward(model, data)
    body = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "base")
    origin = np.array([1.0, 0.1, 0.25])
    for angle in (0.0, math.pi / 2, math.pi, -math.pi / 2):
        vec = np.array([math.cos(angle), math.sin(angle), 0.0])
        geomid = np.zeros(1, dtype=np.int32)
        mj = mujoco.mj_ray(model, data, origin, vec, None, 1, body, geomid)
        flat = world.raycast((1.0, 0.1), angle, 20.0)
        assert mj == pytest.approx(flat, abs=0.03)  # walls are 5 cm thick boxes


def _georg(world: World, start: Pose, box: tuple | None = None, scene: str = ""):
    # imported here: pib_model is only in the engine image, the tests above run without it
    motor_mapping = import_module("pib_model.mapping").MotorMapping
    world_class = import_module("sim_engine_mujoco.mujoco_world").MuJoCoWorld
    robot = import_module("sim_engine_mujoco.robot_mjcf")
    with open(os.path.join(ROBOT, "mapping.json"), encoding="utf-8") as stream:
        mapping = json.load(stream)
    with open(os.path.join(ROBOT, "pib_limits.yaml"), encoding="utf-8") as stream:
        limits = robot.motor_limits(yaml.safe_load(stream), motor_mapping(mapping).motor_names)
    scene = mujoco.MjSpec.from_string(scene or world_mjcf(world))
    if box:
        scene.worldbody.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=box[0], pos=box[1])
    georg = robot.robot_spec(os.path.join(ROBOT, "georg_physics.urdf"), mapping, limits)
    return world_class(georg, scene, start, motor_mapping(mapping))


def _run(georg, seconds: float, velocity=(0.0, 0.0, 0.0)):
    for _ in range(int(seconds / 0.02)):
        measured = georg.step(velocity, 0.02)
    return measured


EMPTY = World([], [], [], {})


@need_robot
def test_georg_has_26_motors_and_20_couplings_and_weighs_pib_plus_base():
    georg = _georg(EMPTY, Pose(0.0, 0.0, 0.0))
    motors = [georg.model.actuator(i).name for i in range(georg.model.nu)]
    assert len(motors) == 3 + 26 and motors[:3] == ["vx", "vy", "wz"]
    assert georg.model.neq == 20
    assert sum(georg.model.body_mass) == pytest.approx(14.41 + 30.0, rel=0.01)


@need_robot
def test_base_stays_without_command():
    georg = _georg(EMPTY, Pose(1.0, 2.0, 0.5))
    _run(georg, 2.0)
    assert math.dist(georg.pose[:2], (1.0, 2.0)) < 0.01


@need_robot
def test_arm_stops_at_a_plate_in_its_way():
    free = _georg(EMPTY, Pose(0.0, 0.0, 0.0))
    plate = ((0.1, 0.1, 0.01), (0.2, -0.55, 1.45))  # half sizes, centre: under the right hand
    blocked = _georg(EMPTY, Pose(0.0, 0.0, 0.0), plate)
    for georg in (free, blocked):
        # from the zero pose (arm up to the side) forward and down to 1.37 m
        assert georg.set_motors([("shoulder_vertical_right", -1.4)]) == []
        _run(georg, 2.0)
    palm = [g.data.xpos[g.model.body("d01_r_palm_right").id] for g in (free, blocked)]
    assert palm[0][2] < 1.42  # free: the hand passes the plate height
    assert palm[1][2] > 1.46  # blocked: the hand stays on the plate
    assert not np.isnan(blocked.data.qpos).any()


@need_robot
def test_trajectory_with_an_unknown_motor_moves_nothing_and_angles_are_measured():
    georg = _georg(EMPTY, Pose(0.0, 0.0, 0.0))
    assert georg.set_motors([("turn_head_motor", 0.5), ("no_such_motor", 0.1)]) == ["no_such_motor"]
    _run(georg, 1.0)
    assert georg.motor_centideg()["turn_head_motor"] == pytest.approx(0.0, abs=100)
    georg.set_motors([("turn_head_motor", 0.5)])
    _run(georg, 1.0)
    assert georg.motor_centideg()["turn_head_motor"] == pytest.approx(
        math.degrees(0.5) * 100, abs=200
    )


@need_robot
def test_the_arm_lifts_itself_into_a_raised_pose():
    with open(os.path.join(ROBOT, "pib_poses.yaml"), encoding="utf-8") as stream:
        poses = yaml.safe_load(stream)["poses"]
    georg = _georg(EMPTY, Pose(0.0, 0.0, 0.0))
    georg.hold(poses["fahren"])
    georg.set_motors(poses["arm_hoch"].items())  # the 3.25 kg arm held up and to the side
    _run(georg, 3.0)
    measured = georg.motor_centideg()
    for motor, angle in poses["arm_hoch"].items():
        assert measured[motor] == pytest.approx(math.degrees(angle) * 100, abs=300), motor


@need_robot
def test_georg_drives_reports_body_velocity_and_sees_walls_not_itself():
    world = World.from_yaml(MAP)
    georg = _georg(world, Pose(1.0, 0.1, math.pi / 2))
    velocity = _run(georg, 1.0, (0.2, 0.0, 0.0))
    assert velocity == pytest.approx((0.2, 0, 0), abs=0.01)
    assert georg.pose.x == pytest.approx(1.0, abs=0.01)
    assert 0.25 < georg.pose.y < 0.35
    origin = georg.pose[:2]
    assert georg.rays(origin, [0.0], 20) == pytest.approx(
        [world.raycast(origin, 0.0, 20)], abs=0.03
    )


@need_robot
def test_georg_is_not_placed_into_a_wall_and_must_start_free():
    world = World.from_yaml(MAP)
    georg = _georg(world, Pose(1.0, 0.1, 0.0))
    target = Pose(1.0, 0.5, math.pi / 2)
    assert georg.place(target)
    assert georg.pose == pytest.approx(target, abs=1e-6)
    assert not georg.place(Pose(1.0, 1.44, 0.0))  # TV wall at y = 1.44
    assert georg.pose == pytest.approx(target, abs=1e-3)
    blocked = _georg(world, Pose(1.0, 1.44, 0.0))  # the start is checked in the start posture
    with pytest.raises(ValueError):
        blocked.hold({})


@need_robot
def test_the_start_is_checked_in_the_posture_georg_holds():
    lamp = ((0.1, 0.1, 0.02), (0.0, -0.58, 1.78))  # over the right hand raised in the zero pose
    georg = _georg(EMPTY, Pose(0.0, 0.0, 0.0), lamp)
    georg.hold({"shoulder_vertical_right": -1.4})  # arm down: free


VASE_ON_TABLE = (
    '<geom type="box" pos="1.5 0 0.2" size="0.3 0.3 0.2"/>',
    '<body name="vase_1" pos="1.5 0 0.4"><freejoint name="vase_1"/><geom type="box" '
    f'pos="0 0 0.1" size="0.05 0.05 0.1" mass="0.8" {OBJECT_COLLISION}/></body>',
)


@need_robot
def test_georg_starts_beside_a_vase_on_a_table_and_reset_puts_it_back():
    georg = _georg(EMPTY, Pose(0.0, 0.0, 0.0), scene=scene_mjcf(*VASE_ON_TABLE))
    assert georg.place(Pose(0.2, 0.0, 0.0))  # the vase touches the table, not Georg
    vase = georg.model.body("vase_1").id
    start = georg.data.xpos[vase].copy()
    georg.data.qvel[georg.model.joint("vase_1").dofadr[0]] = 2.0  # knocked off the table
    _run(georg, 1.0)
    assert georg.data.xpos[vase][2] < 0.2
    georg.reset()
    assert georg.data.xpos[vase] == pytest.approx(start, abs=1e-6)
