#!/usr/bin/env python3
"""Check a running simulator engine against the driver contract in ``sim_contract.yaml``.

- ContractProbe: reads the engine's ends from the ROS graph and measures frame and rate
- main: prints every break and exits with 1 if there is one
"""

import argparse
import sys

import rclpy
import yaml
from rclpy.action import get_action_server_names_and_types_by_node
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSPresetProfiles, QoSProfile, ReliabilityPolicy
from rosidl_runtime_py.utilities import get_message

from core_contract import Endpoint, endpoint_breaks, sample_breaks

NODE_NAME = "sim_contract_probe"
MEASURE_S = 5.0  # sim time over which rates are measured
TIMEOUT_S = 30.0  # wall time to wait for the measurement
RELIABILITY = {ReliabilityPolicy.RELIABLE: "reliable", ReliabilityPolicy.BEST_EFFORT: "best_effort"}
DURABILITY = {
    DurabilityPolicy.VOLATILE: "volatile",
    DurabilityPolicy.TRANSIENT_LOCAL: "transient_local",
}
LATCHED = QoSProfile(
    depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL
)


class ContractProbe(Node):
    """Look at the engine's nodes and listen to the topics they must publish."""

    def __init__(self, rows: list[dict]) -> None:
        """Subscribe to every published topic of the contract.

        Args:
            rows: Contract rows of kind ``publisher``.
        """
        super().__init__(
            NODE_NAME, parameter_overrides=[rclpy.Parameter("use_sim_time", value=True)]
        )
        self.stamps: dict[str, list[float]] = {row["name"]: [] for row in rows}
        self.frames: dict[str, str | None] = {}
        for row in rows:
            # best effort hears reliable and best-effort ends; latched topics need a latched reader
            latched = row.get("durability") == "transient_local"
            qos = LATCHED if latched else QoSPresetProfiles.SENSOR_DATA.value
            self.create_subscription(
                get_message(row["type"]),
                row["name"],
                lambda msg, n=row["name"]: self.on_message(n, msg),
                qos,
            )

    def on_message(self, name: str, message: object) -> None:
        """Note the time and the frame of one message.

        Args:
            name: Contract topic name.
            message: The received message; its header stamp is the time, else its arrival in sim time
                (arrival alone is coarse: messages between two clock ticks share one time).
        """
        header = getattr(message, "header", None)
        stamp = header.stamp.sec + header.stamp.nanosec * 1e-9 if header else None
        self.stamps[name].append(stamp if stamp else self.get_clock().now().nanoseconds * 1e-9)
        self.frames[name] = header.frame_id if header else None

    def endpoints(self, nodes: list[str]) -> list[Endpoint]:
        """Collect the topic, service and action ends of the given nodes.

        Args:
            nodes: Node names in the root namespace.
        Returns:
            Every end of these nodes, topics with their reliability.
        """
        ends = []
        for node in nodes:
            ends += self._topic_ends(node, "publisher", self.get_publisher_names_and_types_by_node)
            ends += self._topic_ends(
                node, "subscription", self.get_subscriber_names_and_types_by_node
            )
            ends += [
                Endpoint(n.lstrip("/"), "service", t[0], node)
                for n, t in self.get_service_names_and_types_by_node(node, "/")
            ]
            ends += [
                Endpoint(n.lstrip("/"), "action", t[0], node)
                for n, t in get_action_server_names_and_types_by_node(self, node, "/")
            ]
        return ends

    def rate_hz(self, name: str) -> float | None:
        """Mean rate of a topic over the measurement.

        Args:
            name: Contract topic name.
        Returns:
            Messages per sim second, None with fewer than two messages.
        """
        stamps = self.stamps[name]
        if len(stamps) < 2 or stamps[-1] <= stamps[0]:
            return None if not stamps else 0.0
        return (len(stamps) - 1) / (stamps[-1] - stamps[0])

    def _topic_ends(self, node: str, kind: str, names_and_types) -> list[Endpoint]:
        info = (
            self.get_publishers_info_by_topic
            if kind == "publisher"
            else self.get_subscriptions_info_by_topic
        )
        ends = []
        for name, types in names_and_types(node, "/"):
            qos = [i.qos_profile for i in info(name) if i.node_name == node]
            policies = (
                (RELIABILITY.get(qos[0].reliability, ""), DURABILITY.get(qos[0].durability, ""))
                if qos
                else ("", "")
            )
            ends.append(Endpoint(name.lstrip("/"), kind, types[0], node, *policies))
        return ends


def measure(probe: ContractProbe) -> None:
    """Spin until MEASURE_S of sim time passed since the first clock, or TIMEOUT_S of wall time.

    Args:
        probe: The probe node.
    """
    wall = Clock(clock_type=ClockType.SYSTEM_TIME)  # the timeout must run even without /clock
    start_wall = wall.now().nanoseconds * 1e-9
    start = None
    while wall.now().nanoseconds * 1e-9 - start_wall < TIMEOUT_S:
        rclpy.spin_once(probe, timeout_sec=0.1)
        now = probe.get_clock().now().nanoseconds * 1e-9
        if now > 0 and start is None:
            start = now
        if start is not None and now - start >= MEASURE_S:
            return


def main() -> None:
    """Probe the engine and print the breaks of the contract."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", help="path of sim_contract.yaml")
    parser.add_argument("engine_nodes", nargs="+", help="names of the engine's nodes")
    args = parser.parse_args()
    with open(args.contract, encoding="utf-8") as file:
        contract = yaml.safe_load(file)
    published = [r for r in contract["provides"] if r["kind"] == "publisher"]
    rclpy.init()
    probe = ContractProbe(published)
    measure(probe)
    breaks = endpoint_breaks(contract, probe.endpoints(args.engine_nodes), set(args.engine_nodes))
    for row in published:
        breaks += sample_breaks(row, probe.frames.get(row["name"]), probe.rate_hz(row["name"]))
    probe.destroy_node()
    rclpy.shutdown()
    for line in breaks:
        print(f"BREAK {line}")
    print(f"{len(breaks)} breaks of {args.contract}")
    sys.exit(1 if breaks else 0)


if __name__ == "__main__":
    main()
