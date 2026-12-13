FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws


# todo make this work over rosdep
# Q: is there a way to add rosdep dependencies without a ros package
RUN apt-get update && apt-get install --no-install-recommends -y \
    ros-jazzy-joy-linux \
    ros-jazzy-diagnostic-updater \
    ros-jazzy-tf2 \
    ros-jazzy-tf2-ros \
    ros-jazzy-tf2-geometry-msgs \
    ros-jazzy-tf2-sensor-msgs \
    ros-jazzy-twist-mux

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

# clone directly into ws folder
# pinned: hotfix/single_channel_motor_controller (2026-06-11) and main (2026-02-17)
RUN git clone https://github.com/EduArt-Robotik/edu_robot.git && \
    git -C edu_robot checkout 9dc60cbd1fc170bf47d4c6358b1797e483b28dd3 && \
    git clone https://github.com/EduArt-Robotik/edu_robot_control.git && \
    git -C edu_robot_control checkout 3a0cc4a960a98ffac8e047a8149f704ed112736b

COPY twist_limiter/ twist_limiter/
COPY twist_zero_unautorepeater/ twist_zero_unautorepeater/

RUN rosdep install --from-paths . --ignore-src -r -y && \
    rm -rf /var/lib/apt/lists/*

RUN /bin/bash -c "\
    source /ws/install/setup.bash && \
    colcon build --symlink-install \
    "

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
