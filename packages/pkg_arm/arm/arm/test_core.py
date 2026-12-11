import math
from types import SimpleNamespace

import pytest
from pib_sdk.kinematics import InverseKinematicsBehindBodyError, InverseKinematicsWorkspaceError

from arm.core import Code, Motors, ik_target_mm, solve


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
