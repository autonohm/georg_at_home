# syntax=docker/dockerfile:1
# pib-3d URDF of pkg_pib_model (same pinned release), for the reachability map
FROM pib_model AS pib_urdf

FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
WORKDIR /ws

COPY ./body_kinematics/package.xml /tmp/body_kinematics/package.xml
# pib-sdk 0.9.1 (pib-rocks/pib-sdk, pinned): inverse kinematics of pib's arms, the same the
# pib-backend uses. Pinocchio comes from ROS (rosdep: ros-jazzy-pinocchio, built for the system
# numpy), so pib-sdk is installed without its pip dependencies; roslibpy is needed for its import.
ARG PIB_SDK_COMMIT=f7ad48355ac77c351d164f4e9dd68b4ff57715ad
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked --mount=type=cache,target=/root/.cache/pip \
    source /ws/install/setup.bash && apt-get update \
    && apt-get install -y --no-install-recommends python3-pip git \
    && rosdep install --from-paths /tmp/body_kinematics --ignore-src -r -y \
    && python3 -m pip install --break-system-packages roslibpy==2.1.0 \
    && python3 -m pip install --break-system-packages --no-deps \
       "pib-sdk @ git+https://github.com/pib-rocks/pib-sdk@${PIB_SDK_COMMIT}"

# DLR-MO/reachability_map (MIT, MoveIt 2): voxel map of what a palm can reach. Two patches:
# its markers name the frame "link1" (marked "todo hack" upstream) -> planning frame (root);
# its argument parser rejects the ROS arguments of a launch file -> they are removed first.
ARG REACHABILITY_MAP_COMMIT=690f93a5a0876b90c6b31805853a51a0c4b983d8
ARG REACHABILITY_MAP_SRC=/ws/reachability_map_src/src/reachability_map_moveit.cpp
RUN git clone https://github.com/DLR-MO/reachability_map.git /ws/reachability_map_src \
    && git -C /ws/reachability_map_src checkout -q "$REACHABILITY_MAP_COMMIT" \
    && sed -i 's|marker.header.frame_id = "link1";|marker.header.frame_id = planning_scene_->getPlanningFrame();|' \
       "$REACHABILITY_MAP_SRC" \
    && sed -i 's|args.parse_args(argc, argv);|args.parse_args(rclcpp::remove_ros_arguments(argc, argv));|' \
       "$REACHABILITY_MAP_SRC" \
    && grep -q getPlanningFrame "$REACHABILITY_MAP_SRC" && grep -q remove_ros_arguments "$REACHABILITY_MAP_SRC"
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update \
    && rosdep install --from-paths /ws/reachability_map_src --ignore-src -r -y \
    && colcon build --packages-select reachability_map_moveit --cmake-args -DCMAKE_BUILD_TYPE=Release
COPY --from=pib_urdf /ws/pib_model/model/pib.urdf /ws/model/pib.urdf

COPY ./body_kinematics /ws/body_kinematics
RUN source /ws/install/setup.bash && colcon build --packages-select body_kinematics

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
