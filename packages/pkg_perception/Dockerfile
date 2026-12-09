FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

# georg_perception_msgs comes from the base image
COPY ./perception /ws/perception

RUN source /ws/install/setup.bash && apt-get update && \
    rosdep install --from-paths perception --ignore-src -r -y && \
    rm -rf /var/lib/apt/lists/*

RUN source /ws/install/setup.bash && colcon build --packages-select perception

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
