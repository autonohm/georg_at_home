# syntax=docker/dockerfile:1

# ---------- build stage ----------
FROM georg-ros:jazzy AS builder

SHELL ["/bin/bash", "-c"]
ENV DEBIAN_FRONTEND=noninteractive

# libclang for r2r bindings, the rest are Bevy's Linux build deps
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        build-essential \
        pkg-config \
        clang \
        libclang-dev \
        libasound2-dev \
        libudev-dev \
        libwayland-dev \
        libxkbcommon-dev

# edition 2024 needs a recent Rust, the Ubuntu package is too old
# pipefail: otherwise a failed download still exits 0 and caches a layer without cargo
RUN set -o pipefail && \
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | \
    sh -s -- -y --profile minimal --default-toolchain stable && \
    /root/.cargo/bin/cargo --version
ENV PATH=/root/.cargo/bin:$PATH

# 1. ROS interface package (r2r generates its Rust types from it)
#    copied separately so it is only rebuilt when the interfaces change
WORKDIR /face_ws
COPY georg_face/pib_face_interfaces/ georg_face/pib_face_interfaces/
RUN source /opt/ros/${ROS_DISTRO}/setup.bash && \
    colcon build --base-paths georg_face/pib_face_interfaces

# 2. Rust app (cache mounts keep crates and build artifacts between rebuilds)
COPY georg_face/ georg_face/
WORKDIR /face_ws/georg_face
RUN --mount=type=cache,target=/root/.cargo/registry \
    --mount=type=cache,target=/root/.cargo/git \
    --mount=type=cache,target=/face_ws/georg_face/target \
    source /opt/ros/${ROS_DISTRO}/setup.bash && \
    source /face_ws/install/setup.bash && \
    cargo build --release && \
    cp target/release/pib_ui_rs /face_ws/pib_ui_rs

# ---------- runtime stage ----------
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
ENV DEBIAN_FRONTEND=noninteractive

# Bevy runtime libs (X11/Wayland windowing, Vulkan/GL, audio, input)
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
        libasound2t64 \
        libudev1 \
        libx11-6 \
        libxcursor1 \
        libxrandr2 \
        libxi6 \
        libxkbcommon0 \
        libxkbcommon-x11-0 \
        libwayland-client0 \
        libvulkan1 \
        mesa-vulkan-drivers \
        libgl1 \
        libegl1

COPY --from=builder /face_ws/install /face_ws/install
COPY --from=builder /face_ws/pib_ui_rs /usr/local/bin/pib_ui_rs

# source the face interfaces after the base workspace
RUN sed -i '/source "\/ws\/install\/setup.bash"/a source "/face_ws/install/setup.bash" --' /ros_entrypoint.sh && \
    echo "source /face_ws/install/setup.bash" >> /root/.bashrc

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["pib_ui_rs"]
