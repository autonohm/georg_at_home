# syntax=docker/dockerfile:1
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
WORKDIR /ws

# package.xml first: a code change does not run rosdep again; apt cache mount see base image
COPY ./examples/package.xml /ws/examples/package.xml
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update && \
    rosdep install --from-paths examples --ignore-src -y

COPY ./examples /ws/examples

RUN source /ws/install/setup.bash && colcon build --packages-select examples

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["ros2", "launch", "examples", "examples.launch.py"]
