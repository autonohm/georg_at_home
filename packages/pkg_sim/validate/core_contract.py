"""Compare what a simulator engine offers with the driver contract in ``sim_contract.yaml``.

- Endpoint: one topic, service or action end as the ROS graph shows it
- endpoint_breaks: missing, wrongly typed or forbidden interfaces of the engine
- sample_breaks: wrong frame or rate of received messages
"""

from dataclasses import dataclass

RATE_TOLERANCE = 0.2  # measured rate may differ by ±20 % from the driver's


@dataclass(frozen=True)
class Endpoint:
    """One end of an interface in the ROS graph.

    Args:
        name: Topic, service or action name without leading slash.
        kind: ``publisher``, ``subscription``, ``service`` or ``action`` (server).
        type: Interface type, e.g. ``sensor_msgs/msg/LaserScan``.
        node: Name of the node that owns the end.
        reliability: ``reliable`` or ``best_effort`` for topics, empty otherwise.
        durability: ``volatile`` or ``transient_local`` (latched) for topics, empty otherwise.
    """

    name: str
    kind: str
    type: str
    node: str
    reliability: str = ""
    durability: str = ""


def endpoint_breaks(contract: dict, endpoints: list[Endpoint], engine_nodes: set[str]) -> list[str]:
    """List every way the engine's interfaces break the contract.

    Args:
        contract: Parsed ``sim_contract.yaml`` with the lists ``provides`` and ``forbidden``.
        endpoints: All interface ends seen in the ROS graph.
        engine_nodes: Names of the nodes that make up the engine.
    Returns:
        One readable line per break, in contract order; empty when the engine meets the contract.
    """
    own = [e for e in endpoints if e.node in engine_nodes]
    breaks = []
    for row in contract["provides"]:
        breaks += _row_breaks(
            row, [e for e in own if (e.name, e.kind) == (row["name"], row["kind"])]
        )
    for row in contract["forbidden"]:
        if any((e.name, e.kind) == (row["name"], row["kind"]) for e in own):
            breaks.append(f"{row['name']}: {row['kind']} must not come from the engine")
    return breaks


def sample_breaks(row: dict, frame: str | None, rate_hz: float | None) -> list[str]:
    """List how received messages of one contract row break it.

    Args:
        row: Contract row; ``frame`` and ``rate_hz`` are checked when given.
        frame: ``header.frame_id`` of the received messages, None without header or message.
        rate_hz: Measured rate in sim time, None when no message came.
    Returns:
        One readable line per break; empty when frame and rate match.
    """
    name = row["name"]
    if rate_hz is None:
        return [f"{name}: no message"]
    breaks = []
    if "frame" in row and frame != row["frame"]:
        breaks.append(f"{name}: frame {frame}, expected {row['frame']}")
    expected = row.get("rate_hz")
    if expected and abs(rate_hz - expected) > RATE_TOLERANCE * expected:
        breaks.append(
            f"{name}: {rate_hz:.1f} Hz, expected {expected:.1f} Hz ± {RATE_TOLERANCE * 100:.0f} %"
        )
    return breaks


def _row_breaks(row: dict, matches: list[Endpoint]) -> list[str]:
    if not matches:
        return [f"{row['name']}: no {row['kind']} from the engine"]
    end = matches[0]
    if end.type != row["type"]:
        return [f"{row['name']}: type {end.type}, expected {row['type']}"]
    return [
        f"{row['name']}: {policy} {getattr(end, policy)}, expected {row[policy]}"
        for policy in ("reliability", "durability")
        if policy in row and getattr(end, policy) != row[policy]
    ]
