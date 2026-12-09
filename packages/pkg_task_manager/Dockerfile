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
    portaudio19-dev \
    ros-jazzy-py-trees \
    ros-jazzy-py-trees-ros \
    ros-jazzy-nav2-msgs \
    ros-jazzy-tf2-ros-py \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --no-cache-dir --break-system-packages \
    numpy==1.26.4 \
    tensorflow==2.16.2 \
    tensorflow-hub==0.16.1 \
    tf_keras==2.16.0 \
    PyAudio==0.2.14 \
    faster-whisper==1.2.1

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

COPY ./georg_task_manager /ws/georg_task_manager
COPY ./maps /root/georg_maps

RUN rosdep install --from-paths . --ignore-src -r -y && \
    rm -rf /var/lib/apt/lists/*

RUN /bin/bash -c "\
    source /opt/ros/jazzy/setup.bash && \
    colcon build --symlink-install \
    "


ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]