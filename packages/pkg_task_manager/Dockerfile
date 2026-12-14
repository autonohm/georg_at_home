FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3-colcon-common-extensions \
    python3-rosdep \
    python3-pip \
    python3-dev \
    build-essential \
    git \
    ros-jazzy-nav2-msgs \
    ros-jazzy-tf2-ros-py \
    && rm -rf /var/lib/apt/lists/*

# RAI (RobotecAI) for the agent mode, pinned; Ollama is reached over HTTP, no model in here
RUN python3 -m pip install --no-cache-dir --break-system-packages rai-core==2.14.1

COPY --from=runner /opt/mission_interfaces /opt/mission_interfaces

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

COPY ./task_manager /ws/task_manager

RUN source /ws/install/setup.bash && source /opt/mission_interfaces/local_setup.bash && \
    rosdep install --from-paths /ws/task_manager --ignore-src -r -y && \
    rm -rf /var/lib/apt/lists/*

RUN /bin/bash -c "\
    source /opt/ros/jazzy/setup.bash && \
    source /opt/mission_interfaces/local_setup.bash && \
    colcon build --base-paths /ws/task_manager --install-base /opt/task_manager --symlink-install \
    "

RUN sed -i '/^exec/i source "/opt/mission_interfaces/local_setup.bash"\nsource "/opt/task_manager/local_setup.bash"' /ros_entrypoint.sh

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]