FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

RUN apt-get update && apt-get install -y --no-install-recommends python3-pip && \
    rm -rf /var/lib/apt/lists/*

# pib_sdk stand-in: forwards the gesture calls to pib-sdk-service (robot only), no dependencies
COPY ./pib_sdk_shim /opt/pib_sdk_shim
RUN python3 -m pip install --no-cache-dir --break-system-packages --no-deps /opt/pib_sdk_shim && \
    python3 -c "from pib_sdk.control import *; print('pib_sdk shim ok')"

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

# georg_gesture_msgs and pib-backend's datatypes come from the base image
COPY ./pib_gestures_action /ws/pib_gestures_action
COPY ./pib_facefollow_action /ws/pib_facefollow_action

RUN source /ws/install/setup.bash && apt-get update && \
    rosdep install --from-paths pib_gestures_action pib_facefollow_action --ignore-src -r -y && \
    rm -rf /var/lib/apt/lists/*

RUN source /ws/install/setup.bash && \
    colcon build --symlink-install --packages-select pib_gestures_action pib_facefollow_action

RUN chmod +x /ws/install/pib_gestures_action/lib/pib_gestures_action/pib_gestures_* && \
    chmod +x /ws/install/pib_facefollow_action/lib/pib_facefollow_action/pib_facefollow_*

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
