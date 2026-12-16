# syntax=docker/dockerfile:1
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

# rosbag2 (MCAP) and every georg_*_msgs come from the base image
# package.xml first: a code change does not run rosdep again; apt cache mount see base image
COPY ./replay/package.xml /ws/replay/package.xml
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update && \
    rosdep install --from-paths replay --ignore-src -r -y

COPY ./replay /ws/replay

RUN source /ws/install/setup.bash && colcon build --packages-select replay

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
