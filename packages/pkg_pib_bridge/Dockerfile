# syntax=docker/dockerfile:1
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

# georg_speech_msgs and pib-backend's datatypes come from the base image
# package.xml first: a code change does not run rosdep again; apt cache mount see base image
COPY ./pib_bridge/package.xml /ws/pib_bridge/package.xml
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update && \
    rosdep install --from-paths pib_bridge --ignore-src -r -y

COPY ./pib_bridge /ws/pib_bridge

RUN source /ws/install/setup.bash && colcon build --packages-select pib_bridge

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
