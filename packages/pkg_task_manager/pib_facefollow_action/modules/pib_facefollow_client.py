#!/usr/bin/env python3

import rclpy

from rclpy.node import Node
from rclpy.action import ActionClient

from pib_facefollow_action.action import PibFaceFollowInterface


class FaceFollowClient(Node):

    def __init__(self):
        super().__init__("face_follow_client")

        self._client = ActionClient(
            self,
            PibFaceFollowInterface,
            "face_follow_interface"
        )

        self._goal_handle = None


    def start(self):

        self._client.wait_for_server()

        goal = PibFaceFollowInterface.Goal()
        goal.use_yunet = True
        goal.no_tilt = False
        goal.gain = 0.3
        goal.return_home = True

        self.get_logger().info("Starte Face Following")

        future = self._client.send_goal_async(goal)
        future.add_done_callback(self.goal_response_callback)


    def goal_response_callback(self, future):

        self._goal_handle = future.result()

        if not self._goal_handle.accepted:
            self.get_logger().error("Goal abgelehnt")
            return

        self.get_logger().info("Face Following aktiv")

        result_future = self._goal_handle.get_result_async()
        result_future.add_done_callback(self.result_callback)


    def result_callback(self, future):

        result = future.result().result
        self.get_logger().info(f"Ergebnis: {result.message}")

        return result


    def stop(self):

        if self._goal_handle is None:
            self.get_logger().warning("Kein aktives Goal")
            return

        self.get_logger().info("Stoppe Face Following")
        self._goal_handle.cancel_goal_async()


def main():

    rclpy.init()

    node = FaceFollowClient()
    node.start()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.stop()

    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()