# syntax=docker/dockerfile:1
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
    python3-colcon-common-extensions \
    python3-rosdep \
    python3-pip \
    python3-dev \
    build-essential \
    git \
    ros-jazzy-nav2-msgs \
    ros-jazzy-tf2-ros-py

# RAI (RobotecAI) for the agent mode, pinned; Ollama is reached over HTTP, no model in here
RUN --mount=type=cache,target=/root/.cache/pip \
    python3 -m pip install --break-system-packages rai-core==2.14.1

COPY --from=runner /opt/mission_interfaces /opt/mission_interfaces

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

# package.xml first: a code change does not run rosdep again
COPY ./task_manager/package.xml /ws/task_manager/package.xml

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && source /opt/mission_interfaces/local_setup.bash && \
    rosdep install --from-paths /ws/task_manager --ignore-src -r -y

COPY ./task_manager /ws/task_manager
RUN /bin/bash -c "\
    source /opt/ros/jazzy/setup.bash && \
    source /opt/mission_interfaces/local_setup.bash && \
    colcon build --base-paths /ws/task_manager --install-base /opt/task_manager --symlink-install \
    "

RUN sed -i '/^exec/i source "/opt/mission_interfaces/local_setup.bash"\nsource "/opt/task_manager/local_setup.bash"' /ros_entrypoint.sh

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]