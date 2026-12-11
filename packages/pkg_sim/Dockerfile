FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
WORKDIR /ws

RUN apt-get update && apt-get install -y --no-install-recommends python3-pip \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m pip install --no-cache-dir --break-system-packages mujoco==3.16.0 zstandard==0.23.0

COPY georg_sim/package.xml /tmp/georg_sim/package.xml
RUN source /ws/install/setup.bash && apt-get update \
    && rosdep install --from-paths /tmp/georg_sim --ignore-src -y \
    && apt-get install -y --no-install-recommends libegl-mesa0 libgl1-mesa-dri \
    && rm -rf /var/lib/apt/lists/*

COPY georg_sim /ws/georg_sim
RUN source /ws/install/setup.bash && colcon build --packages-select georg_sim

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
