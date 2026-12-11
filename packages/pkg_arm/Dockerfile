FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
WORKDIR /ws

COPY ./arm/package.xml /tmp/arm/package.xml
# pib-sdk 0.9.1 (pib-rocks/pib-sdk, pinned): inverse kinematics of pib's arms, the same the
# pib-backend uses. Pinocchio comes from ROS (rosdep: ros-jazzy-pinocchio, built for the system
# numpy), so pib-sdk is installed without its pip dependencies; roslibpy is needed for its import.
ARG PIB_SDK_COMMIT=f7ad48355ac77c351d164f4e9dd68b4ff57715ad
RUN source /ws/install/setup.bash && apt-get update \
    && apt-get install -y --no-install-recommends python3-pip git \
    && rosdep install --from-paths /tmp/arm --ignore-src -r -y \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m pip install --no-cache-dir --break-system-packages roslibpy==2.1.0 \
    && python3 -m pip install --no-cache-dir --break-system-packages --no-deps \
       "pib-sdk @ git+https://github.com/pib-rocks/pib-sdk@${PIB_SDK_COMMIT}"

COPY ./arm /ws/arm
RUN source /ws/install/setup.bash && colcon build --packages-select arm

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
