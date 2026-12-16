# syntax=docker/dockerfile:1
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
    git build-essential python3-colcon-common-extensions python3-rosdep

# both frontier explorers from source at fixed commits (no Jazzy apt packages);
# P9 compares them in the sim (packages/pkg_explore/validate/check_explore.bash).
# RViz plugin and multi-robot map_merge are not used: rosdep would pull in Qt and OpenCV
RUN git clone https://github.com/mertgulerx/frontier_exploration_ros2.git /ws/explore_src/frontier && \
    git -C /ws/explore_src/frontier checkout b8999d7 && \
    git clone https://github.com/robo-friends/m-explore-ros2.git /ws/explore_src/m_explore && \
    git -C /ws/explore_src/m_explore checkout 326cf8a && \
    rm -rf /ws/explore_src/frontier/plugin /ws/explore_src/m_explore/map_merge

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && source /opt/ros/jazzy/setup.bash && \
    rosdep install --from-paths /ws/explore_src --ignore-src -r -y

RUN source /ws/install/setup.bash && \
    colcon build --base-paths /ws/explore_src \
        --cmake-args -DCMAKE_BUILD_TYPE=Release

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
