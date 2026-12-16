# syntax=docker/dockerfile:1
FROM georg-ros:jazzy AS viz

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

ENV DEBIAN_FRONTEND=noninteractive
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get upgrade -y && apt-get install -y \
        btop \
        qt5ct \
        fonts-comfortaa \
        ros-jazzy-joy-linux \
        ros-jazzy-rviz2 \
        ros-jazzy-rqt \
        ros-jazzy-zbar-ros \
        ros-jazzy-rqt-robot-monitor \
        ros-jazzy-rqt-reconfigure \
        ros-jazzy-rqt-tf-tree \
        ros-jazzy-rqt-image-view \
        ros-jazzy-rqt-tf-tree \
        ros-jazzy-image-transport-plugins

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

# clone directly into ws folder
RUN git clone https://github.com/autonohm/georg_description.git

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    rosdep install --from-paths . --ignore-src -r -y

RUN /bin/bash -c "\
    source /ws/install/setup.bash && \
    colcon build --symlink-install \
    "

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]

# Bridge for Lichtblick, without RViz: it forwards only topics and services whose types it
# knows, and it serves the meshes of the robot model (georg_description, pib_model)
FROM georg-ros:jazzy AS foxglove_bridge
SHELL ["/bin/bash", "-c"]
WORKDIR /ws
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
        ros-jazzy-foxglove-bridge \
        ros-jazzy-nav2-msgs \
        ros-jazzy-map-msgs
ARG GEORG_DESCRIPTION_REF=2586a9414ef5ca9548ad1c3b648d155f93a053d6
# no --symlink-install: the bridge serves the mesh files themselves
RUN git clone https://github.com/autonohm/georg_description.git && \
    git -C georg_description checkout "$GEORG_DESCRIPTION_REF" && \
    source /ws/install/setup.bash && colcon build --packages-select georg_description
COPY --from=pib_model_image /ws/install/pib_model /ws/install/pib_model
ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["ros2", "run", "foxglove_bridge", "foxglove_bridge"]

# SuperSplat (MIT): browser viewer for the 3D Gaussian Splatting scene of the sim world
FROM node:22.12.0-bookworm AS splat_viewer_build
# v3.10.2
ARG SUPERSPLAT_REF=ad944eb8aca6eb0eff8c8e9f0e1848b269761b13
RUN git clone https://github.com/playcanvas/supersplat.git /supersplat && \
    git -C /supersplat checkout "$SUPERSPLAT_REF"
WORKDIR /supersplat
RUN --mount=type=cache,target=/root/.npm npm ci && npm run build

FROM nginx:1.27.3-alpine AS splat_viewer
COPY --from=splat_viewer_build /supersplat/dist /usr/share/nginx/html
