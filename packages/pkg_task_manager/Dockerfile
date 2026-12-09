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

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

COPY ./georg_task_manager /ws/georg_task_manager

RUN rosdep install --from-paths . --ignore-src -r -y && \
    rm -rf /var/lib/apt/lists/*

RUN /bin/bash -c "\
    source /opt/ros/jazzy/setup.bash && \
    colcon build --symlink-install \
    "


ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]