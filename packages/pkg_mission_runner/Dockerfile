# syntax=docker/dockerfile:1
FROM georg-ros:jazzy AS interfaces
SHELL ["/bin/bash", "-c"]
WORKDIR /ws

# Build one shared overlay for the two mission containers.
ARG BT_ROS2_REF=72a3bf51dad332c67b99fc3373ccd5242f94f680
RUN git clone https://github.com/BehaviorTree/BehaviorTree.ROS2.git /ws/bt_ros2 && \
    git -C /ws/bt_ros2 checkout "${BT_ROS2_REF}"
COPY --from=task_interfaces . /src/georg_task_manager_msgs
RUN source /opt/ros/jazzy/setup.bash && \
    colcon build --build-base /tmp/build-interfaces --base-paths /src /ws/bt_ros2/btcpp_ros2_interfaces \
      --merge-install --install-base /opt/mission_interfaces --packages-select btcpp_ros2_interfaces georg_task_manager_msgs

FROM georg-ros:jazzy
SHELL ["/bin/bash", "-c"]
WORKDIR /ws
ARG BT_CPP_VERSION=4.11.0-1noble.20261109.015207
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-behaviortree-cpp="${BT_CPP_VERSION}" \
    ros-jazzy-generate-parameter-library ros-jazzy-ament-cmake-gtest ros-jazzy-nav2-msgs
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends libboost-dev
COPY --from=interfaces /opt/mission_interfaces /opt/mission_interfaces
COPY --from=interfaces /ws/bt_ros2/behaviortree_ros2 /ws/behaviortree_ros2
# Fix goal acceptance and cancellation in the pinned action wrapper.
COPY action_callbacks.patch /tmp/action_callbacks.patch
RUN patch -d /ws/behaviortree_ros2 -p1 < /tmp/action_callbacks.patch
RUN test -s /opt/mission_interfaces/include/georg_task_manager_msgs/georg_task_manager_msgs/srv/get_place_pose.hpp
RUN source /opt/ros/jazzy/setup.bash && source /opt/mission_interfaces/local_setup.bash && \
    CMAKE_BUILD_PARALLEL_LEVEL=2 colcon build --base-paths /ws/behaviortree_ros2 \
      --install-base /opt/bt_ros2
COPY mission_runner /ws/mission_runner
RUN source /opt/ros/jazzy/setup.bash && source /ws/install/setup.bash && \
    source /opt/mission_interfaces/local_setup.bash && source /opt/bt_ros2/local_setup.bash && \
    CMAKE_BUILD_PARALLEL_LEVEL=2 colcon build --base-paths /ws/mission_runner \
      --install-base /opt/mission_runner
RUN sed -i '/source "\/ws\/install/a source "/opt/mission_interfaces/local_setup.bash"\nsource "/opt/bt_ros2/local_setup.bash"\nsource "/opt/mission_runner/local_setup.bash"' /ros_entrypoint.sh
