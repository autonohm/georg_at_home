"""Watches the task manager for the P5 gate: mission_status, true speed and what Georg says.

- Watcher: one node in the stack domain, one in the pib-backend domain (fake backend speech)
"""

import os
import threading
import time

import rclpy
from georg_task_manager_msgs.msg import MissionStatus
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String

from motion_samples import Recorder

SERVICE_WAIT_S = 60.0
CALL_TIMEOUT_S = 10.0  # task manager services answer at once
CALL_ATTEMPTS = 3
TERMINAL = {
    MissionStatus.SUCCEEDED: "succeeded",
    MissionStatus.FAILED: "failed",
    MissionStatus.ABORTED: "aborted",
}


class Watcher:
    """Follows mission_status in the stack domain and the fake backend's speech in its own."""

    def __init__(self) -> None:
        """Creates one node per domain and spins both in the background."""
        self.statuses: list[MissionStatus] = []
        self.spoken: list[str] = []
        self.spinners: list[tuple[rclpy.Context, SingleThreadedExecutor, threading.Thread]] = []
        self.node = self._spun_node(int(os.environ["ROS_DOMAIN_ID"]))
        backend = self._spun_node(int(os.environ["PIB_BACKEND_DOMAIN_ID"]))
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.node.create_subscription(
            MissionStatus, "mission_status", self.statuses.append, latched
        )
        backend.create_subscription(
            String, "/fake_pib_backend/spoken", lambda msg: self.spoken.append(msg.data), 10
        )
        self.recorder = Recorder(self.node)
        end = time.time() + SERVICE_WAIT_S
        while backend.count_publishers("/fake_pib_backend/spoken") == 0:
            assert time.time() < end, "fake pib-backend not found"
            time.sleep(0.1)

    def call(self, srv_type: type, name: str, request: object) -> object:
        """Calls a service of the task manager and waits for the answer, asking again if lost.

        A new client's response channel may not be matched yet when the server answers
        ("failed to send response (timeout)", seen in results/2026-12-10/p7_find).

        Args:
            srv_type: Service type.
            name: Service name.
            request: Request to send.

        Returns:
            The response.

        Raises:
            AssertionError: If the service is missing or never answers.
        """
        client = self.node.create_client(srv_type, name)
        assert client.wait_for_service(timeout_sec=SERVICE_WAIT_S), f"{name} missing"
        for _ in range(CALL_ATTEMPTS):
            future = client.call_async(request)
            end = time.time() + CALL_TIMEOUT_S
            while not future.done() and time.time() < end:
                time.sleep(0.05)
            if future.done():
                return future.result()
            client.remove_pending_request(future)
        raise AssertionError(f"{name}: no answer after {CALL_ATTEMPTS} attempts")

    def outcome(self, mission_id: str, since: int, timeout_s: float) -> str | None:
        """Waits for the end of a mission.

        Args:
            mission_id: Mission to wait for.
            since: Index in statuses from which messages count.
            timeout_s: Longest wait.

        Returns:
            "succeeded", "failed", "aborted" or None on timeout.
        """
        end = time.time() + timeout_s
        while time.time() < end:
            for status in self.statuses[since:]:
                if status.mission_id == mission_id and status.state in TERMINAL:
                    return TERMINAL[status.state]
            time.sleep(0.2)
        return None

    def close(self) -> None:
        """Shuts both contexts down and joins the spin threads.

        Without this the threads still spin while Python exits and rclpy aborts (exit 134).
        """
        for context, executor, thread in self.spinners:
            executor.shutdown()
            thread.join(timeout=5.0)
            context.try_shutdown()

    def _spun_node(self, domain: int) -> Node:
        context = rclpy.Context()
        rclpy.init(args=[], context=context, domain_id=domain)
        node = Node(f"mission_probe_{domain}", context=context)
        executor = SingleThreadedExecutor(context=context)
        executor.add_node(node)
        thread = threading.Thread(target=executor.spin, daemon=True)
        thread.start()
        self.spinners.append((context, executor, thread))
        return node
