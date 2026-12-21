# syntax=docker/dockerfile:1
# sim_engine_mujoco: the engine. Slow layers first, code last: a code change (also in sim_worlds,
# compose additional_contexts) rebuilds only the last three steps.
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
WORKDIR /ws
RUN rm -f /etc/apt/apt.conf.d/docker-clean
# apt and pip download into cache mounts of BuildKit (docs.docker.com/build/cache)
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked --mount=type=cache,target=/root/.cache/pip \
    apt-get update && apt-get install -y --no-install-recommends python3-pip \
    && python3 -m pip install --break-system-packages mujoco==3.16.0
COPY --from=sim_worlds package.xml /tmp/sim_worlds/package.xml
COPY package.xml /tmp/sim_engine_mujoco/package.xml
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update && rosdep install --from-paths /tmp/sim_worlds /tmp/sim_engine_mujoco --ignore-src -y
COPY --from=sim_worlds . /ws/sim_worlds
# motor <-> joint conversion of pib (pkg_pib_model, pure Python): imported, not copied in git
COPY --from=pib_model pib_model /opt/pib_model/pib_model
ENV PYTHONPATH=/opt/pib_model
COPY . /ws/sim_engine_mujoco
RUN source /ws/install/setup.bash && colcon build --packages-select sim_worlds sim_engine_mujoco

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
