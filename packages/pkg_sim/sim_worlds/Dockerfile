# syntax=docker/dockerfile:1
# sim_worlds: builds the chosen world (InteriorGS and SAGE-3D from Hugging Face; usd-core, trimesh
# and mujoco turn the SAGE collision USD into the physics world). The other pkg_sim parts copy
# its code in their last steps (compose additional_contexts) and import its world types.
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
WORKDIR /ws
RUN rm -f /etc/apt/apt.conf.d/docker-clean
# apt and pip download into cache mounts of BuildKit (docs.docker.com/build/cache)
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked --mount=type=cache,target=/root/.cache/pip \
    apt-get update && apt-get install -y --no-install-recommends python3-pip \
    && python3 -m pip install --break-system-packages huggingface_hub==2.7.0 zstandard==0.23.0 \
    usd-core==26.11 trimesh==4.5.3 networkx==3.4.2 scipy==1.14.1 mujoco==3.16.0

COPY package.xml /tmp/sim_worlds/package.xml
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update && rosdep install --from-paths /tmp/sim_worlds --ignore-src -y
COPY . /ws/sim_worlds
RUN source /ws/install/setup.bash && colcon build --packages-select sim_worlds

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
