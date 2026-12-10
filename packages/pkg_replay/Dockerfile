FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

# rosbag2 (MCAP) and every georg_*_msgs come from the base image
COPY ./replay /ws/replay

RUN source /ws/install/setup.bash && apt-get update && \
    rosdep install --from-paths replay --ignore-src -r -y && \
    rm -rf /var/lib/apt/lists/*

RUN source /ws/install/setup.bash && colcon build --packages-select replay

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
