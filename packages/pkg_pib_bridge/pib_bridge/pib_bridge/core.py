"""Pure logic of the pib bridge: named poses, joint limits and step durations.

- pose_steps: resolves a pose or sequence name to its pose steps
- pose_angles: motor angles of one pose step
- check_limits: lists the angles of a pose that are outside the joint limits
- step_duration_s: time a pose step needs at a given joint speed
"""

DEFAULT_LIMIT_RAD = 1.5708
STEP_SETTLE_S = 0.3  # servos need a moment after reaching the angle
MAX_STEP_DURATION_S = 5.0


def pose_steps(name: str, library: dict) -> list[str]:
    """Resolves a pose or sequence name to its pose steps.

    Args:
        name: Name of a pose or a sequence in the pose library.
        library: Pose library with the keys `poses` and `sequences` (pib_poses.yaml).

    Returns:
        The pose names to move through in order; empty if the name is unknown.
    """
    sequences = library.get("sequences") or {}
    if name in sequences:
        return list(sequences[name])
    return [name] if name in (library.get("poses") or {}) else []


def pose_angles(step: str, library: dict) -> dict[str, float]:
    """Returns the motor angles of one pose step.

    Args:
        step: Name of a pose in the pose library.
        library: Pose library with the key `poses` (pib_poses.yaml).

    Returns:
        Motor name to angle in rad; empty if the pose is unknown.
    """
    pose = (library.get("poses") or {}).get(step) or {}
    return {motor: float(angle) for motor, angle in pose.items()}


def check_limits(pose: dict[str, float], limits: dict) -> list[str]:
    """Lists the angles of a pose that are outside the joint limits.

    Args:
        pose: Motor name to angle in rad.
        limits: Joint limits with `default_min`, `default_max` and per motor `motors`
            (pib_limits.yaml), all in rad.

    Returns:
        One readable entry per violation; empty if the whole pose is allowed.
    """
    low = limits.get("default_min", -DEFAULT_LIMIT_RAD)
    high = limits.get("default_max", DEFAULT_LIMIT_RAD)
    motors = limits.get("motors") or {}
    violations = []
    for motor, angle in pose.items():
        minimum, maximum = motors.get(motor, (low, high))
        if not minimum <= angle <= maximum:
            violations.append(f"{motor}={angle:.2f} not in [{minimum:.2f}, {maximum:.2f}]")
    return violations


def step_duration_s(pose: dict[str, float], last: dict[str, float], speed_rad_s: float) -> float:
    """Returns the time a pose step needs, from the largest joint move.

    Args:
        pose: Target motor angles in rad.
        last: Motor angles in rad after the previous step; missing motors count as 0.
        speed_rad_s: Assumed joint speed in rad/s.

    Returns:
        Duration in seconds, at most MAX_STEP_DURATION_S.
    """
    move = max((abs(angle - last.get(motor, 0.0)) for motor, angle in pose.items()), default=0.0)
    return min(MAX_STEP_DURATION_S, move / speed_rad_s + STEP_SETTLE_S)
