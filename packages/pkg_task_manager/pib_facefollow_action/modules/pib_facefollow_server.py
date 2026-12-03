#!/usr/bin/env python3

import time
import threading

import rclpy

from rclpy.node import Node
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor

from std_srvs.srv import Trigger

from pib_facefollow_action.action import PibFaceFollowInterface

# Deine bestehende Klasse importieren
from facefollow_modules.face_follow import FaceFollower, parse_args


class FaceFollowActionServer(Node):

    def __init__(self):
        super().__init__("face_follow_action_server")

        self.callback_group = ReentrantCallbackGroup()

        self._lock = threading.Lock()
        self._active_goal = None
        self._stop_event = threading.Event()

        # FaceFollower wird nur einmal erzeugt.
        ### args = parse_args([])
        args = parse_args(["--no-yunet"])
        self.face_follower = FaceFollower(args)
        self.face_follower.enabled = False
        
        # Face Following zunächst deaktivieren.
        self.face_follower.enabled = False

        # Action Server
        self._action_server = ActionServer(
            self,
            PibFaceFollowInterface,
            "face_follow_interface",
            execute_callback=self.execute_callback,
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
            callback_group=self.callback_group,
        )

        # Separater Stop-Service
        self._stop_service = self.create_service(
            Trigger,
            "face_follower/stop",
            self.stop_callback,
            callback_group=self.callback_group,
        )

        self.get_logger().info("FaceFollow Action Server gestartet")

    # -------------------------------------------------
    # Goal akzeptieren
    # -------------------------------------------------

    def goal_callback(self, goal_request):

        with self._lock:
            if self._active_goal is not None:
                self.get_logger().warning(
                    "Face Following läuft bereits."
                )
                return GoalResponse.REJECT

        return GoalResponse.ACCEPT

    # -------------------------------------------------
    # Cancel akzeptieren
    # -------------------------------------------------

    def cancel_callback(self, goal_handle):

        self.get_logger().info("Face Following: Cancel angefordert")

        return CancelResponse.ACCEPT

    # -------------------------------------------------
    # Action ausführen
    # -------------------------------------------------

    def execute_callback(self, goal_handle):

        self.get_logger().info("Face Following gestartet")

        with self._lock:
            self._active_goal = goal_handle

        self._stop_event.clear()

        # Parameter übernehmen
        request = goal_handle.request

        self.face_follower.args.gain = (
            request.gain if request.gain > 0.0 else 0.6
        )

        self.face_follower.args.no_tilt = request.no_tilt
        self.face_follower.enabled = True

        # YuNet starten
        if request.use_yunet:
            self.face_follower._request_yunet()

        result = PibFaceFollowInterface.Result()

        try:

            # Action bleibt aktiv, bis ein Stop oder Cancel kommt.
            while rclpy.ok():

                if goal_handle.is_cancel_requested:

                    self.get_logger().info(
                        "Face Following durch Cancel gestoppt"
                    )

                    result.success = 1
                    result.message = "Face Following abgebrochen"

                    self._cleanup()

                    goal_handle.canceled()
                    return result

                if self._stop_event.wait(timeout=0.1):

                    self.get_logger().info(
                        "Face Following durch Stop-Service gestoppt"
                    )

                    result.success = 1
                    result.message = "Face Following gestoppt"

                    self._cleanup()

                    goal_handle.succeed()
                    return result

            result.success = -1
            result.message = "ROS wurde heruntergefahren"

            self._cleanup()

            goal_handle.abort()
            return result

        finally:
            with self._lock:
                self._active_goal = None

    # -------------------------------------------------
    # Separater Stop-Service
    # -------------------------------------------------

    def stop_callback(self, request, response):

        with self._lock:
            active = self._active_goal is not None

        if not active:
            response.success = -1
            response.message = "Face Following läuft nicht"
            return response

        self._stop_event.set()

        response.success = 0
        response.message = "Stop angefordert"

        return response

    # -------------------------------------------------
    # Aufräumen
    # -------------------------------------------------

    def _cleanup(self):

        self.face_follower.enabled = False

        try:
            self.face_follower.release_yunet()
        except Exception as exc:
            self.get_logger().warning(
                f"YuNet konnte nicht freigegeben werden: {exc}"
            )

        self.get_logger().info("Face Following beendet")


def main(args=None):

    rclpy.init(args=args)

    node = FaceFollowActionServer()

    # Wichtig: Mehrere Threads, damit der Execute-Callback
    # nicht die Sensor-Callbacks und Timer blockiert.
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    executor.add_node(node.face_follower)

    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.face_follower.enabled = False
        node.face_follower.release_yunet()
        executor.shutdown()
        node.destroy_node()
        node.face_follower.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()