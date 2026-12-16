# syntax=docker/dockerfile:1
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends python3-pip

# pib_sdk stand-in: forwards the gesture calls to pib-sdk-service (robot only), no dependencies
COPY ./pib_sdk_shim /opt/pib_sdk_shim
RUN --mount=type=cache,target=/root/.cache/pip \
    python3 -m pip install --break-system-packages --no-deps /opt/pib_sdk_shim && \
    python3 -c "from pib_sdk.control import *; print('pib_sdk shim ok')"

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

# georg_gesture_msgs and pib-backend's datatypes come from the base image
# package.xml first: a code change does not run rosdep again
COPY ./pib_gestures_action/package.xml /ws/pib_gestures_action/package.xml
COPY ./pib_facefollow_action/package.xml /ws/pib_facefollow_action/package.xml

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update && \
    rosdep install --from-paths pib_gestures_action pib_facefollow_action --ignore-src -r -y

COPY ./pib_gestures_action /ws/pib_gestures_action
COPY ./pib_facefollow_action /ws/pib_facefollow_action
RUN source /ws/install/setup.bash && \
    colcon build --symlink-install --packages-select pib_gestures_action pib_facefollow_action

RUN chmod +x /ws/install/pib_gestures_action/lib/pib_gestures_action/pib_gestures_* && \
    chmod +x /ws/install/pib_facefollow_action/lib/pib_facefollow_action/pib_facefollow_*

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
