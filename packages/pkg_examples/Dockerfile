FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
WORKDIR /ws

COPY ./examples /ws/examples

RUN source /ws/install/setup.bash && \
    apt-get update && \
    rosdep install --from-paths examples --ignore-src -y && \
    rm -rf /var/lib/apt/lists/*

RUN source /ws/install/setup.bash && colcon build --packages-select examples

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["ros2", "launch", "examples", "examples.launch.py"]
