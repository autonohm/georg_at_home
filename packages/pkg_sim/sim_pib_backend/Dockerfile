# syntax=docker/dockerfile:1
# sim_pib_backend: the fake pib-backend. Code last: a code change (also in sim_worlds, compose
# additional_contexts) rebuilds only the last three steps.
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
WORKDIR /ws
RUN rm -f /etc/apt/apt.conf.d/docker-clean
COPY --from=sim_worlds package.xml /tmp/sim_worlds/package.xml
COPY package.xml /tmp/sim_pib_backend/package.xml
# apt downloads into cache mounts of BuildKit (docs.docker.com/build/cache)
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update && rosdep install --from-paths /tmp/sim_worlds /tmp/sim_pib_backend --ignore-src -y
COPY --from=sim_worlds . /ws/sim_worlds
COPY . /ws/sim_pib_backend
RUN source /ws/install/setup.bash && colcon build --packages-select sim_worlds sim_pib_backend

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
