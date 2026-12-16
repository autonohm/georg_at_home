# syntax=docker/dockerfile:1
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
WORKDIR /ws

# EduArt driver and joystick control, pinned: hotfix/single_channel_motor_controller (2026-06-11)
# and main (2026-02-17)
RUN git clone https://github.com/EduArt-Robotik/edu_robot.git && \
    git -C edu_robot checkout 9dc60cbd1fc170bf47d4c6358b1797e483b28dd3 && \
    git clone https://github.com/EduArt-Robotik/edu_robot_control.git && \
    git -C edu_robot_control checkout 3a0cc4a960a98ffac8e047a8149f704ed112736b

# package.xml first: a code change does not run rosdep again
COPY ./drive/package.xml /ws/drive/package.xml
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && \
    apt-get update && \
    rosdep install --from-paths . --ignore-src -r -y

COPY ./drive /ws/drive
RUN source /ws/install/setup.bash && colcon build

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["ros2", "launch", "drive", "drive.launch.py"]
