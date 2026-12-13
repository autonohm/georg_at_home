import math
from types import SimpleNamespace

import pytest
from pib_sdk.kinematics import InverseKinematicsBehindBodyError, InverseKinematicsWorkspaceError

from body_kinematics.core import Code, Motors, bounded_arm, ik_target_mm, solve


def _fake_arm(answers):
    """Solver stand-in: prepared joint angles or an exception per call; records the guesses."""
    guesses = []

    def inverse(_xyz, initial_guess_rad=None, **_options):
        guesses.append(initial_guess_rad)
        answer = answers[len(guesses) - 1]
        if isinstance(answer, Exception):
            raise answer
        return answer

    return SimpleNamespace(inverse=inverse, guesses=guesses)


MOTORS = Motors(names=("a", "b"), limits=((-1.5, 1.5), (-1.5, 1.5)), signs=(1.0, -1.0))


def test_solution_inside_motor_limits_is_reachable_with_signs_applied():
    solution = solve(_fake_arm([(0.5, 0.25)]), ((300.0, 0.0, 900.0), None), MOTORS, [])
    assert solution.code == Code.REACHABLE
    assert solution.motor_positions == (0.5, -0.25)


def test_outside_motor_limits_tries_the_guesses_then_names_the_motor():
    arm = _fake_arm([(2.0, 0.0), (0.0, -1.6)])
    solution = solve(arm, ((0.0, 0.0, 0.0), None), MOTORS, [[0.1, 0.1]])
    assert arm.guesses == [None, [0.1, 0.1]]
    assert solution.code == Code.JOINT_LIMIT
    assert "b" in solution.message and not solution.motor_positions


def test_second_guess_can_find_a_solution_inside_the_limits():
    arm = _fake_arm([(2.0, 0.0), (1.0, 0.0)])
    assert solve(arm, ((0.0, 0.0, 0.0), None), MOTORS, [[0.0, 0.0]]).code == Code.REACHABLE


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (InverseKinematicsWorkspaceError("too far"), Code.TOO_FAR),
        (InverseKinematicsBehindBodyError("behind"), Code.BEHIND_BODY),
    ],
)
def test_solver_errors_become_reasons(error, code):
    solution = solve(_fake_arm([error]), ((0.0, 0.0, 0.0), None), MOTORS, [])
    assert solution.code == code and solution.message == str(error)


def test_ik_target_shifts_into_the_model_frame_in_millimetres():
    assert ik_target_mm((0.3, -0.2, 0.1), (0.0, 0.0, 0.7731)) == pytest.approx((300, -200, 873.1))
    assert math.isclose(ik_target_mm((0, 0, 0), (0, 0, 0))[2], 0.0)


def test_bounded_arm_solves_inside_the_motor_limits_with_signs():
    # motor = -joint for the second motor: its motor range -0.5..1.0 is joint range -1.0..0.5
    limits = ((-1.5, 1.5), (-0.5, 1.0), (-1.5, 1.5), (-1.1, 1.1), (-1.5, 1.5), (-1.5, 1.5))
    motors = Motors(names=("m",) * 6, limits=limits, signs=(1.0, -1.0, 1.0, 1.0, 1.0, 1.0))
    arm = bounded_arm("right", motors)
    lower, upper = arm.joint_limits_rad
    assert lower[1] == pytest.approx(-1.0) and upper[1] == pytest.approx(0.5)
    assert lower[5] == pytest.approx(-1.5) and upper[5] == pytest.approx(1.5)
    palm = arm.forward([0.3, -0.4, -0.4, 0.6, 0.2, 1.2]).translation
    solution = solve(arm, (tuple(palm), None), motors, [])
    assert solution.code == Code.REACHABLE
    joints = [s * q for s, q in zip(motors.signs, solution.motor_positions)]
    assert arm.forward(joints).translation == pytest.approx(palm, abs=1.0)  # mm
