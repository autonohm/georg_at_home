# syntax=docker/dockerfile:1
FROM ros:jazzy

WORKDIR /ws

# apt downloads stay in a BuildKit cache mount (docs.docker.com/build/cache): a layer built again,
# here or in a package image on top, takes its packages from there instead of the internet
RUN rm -f /etc/apt/apt.conf.d/docker-clean

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install --no-install-recommends -y \
    ros-${ROS_DISTRO}-diagnostics

# clone directly into ws folder, src folder is optional; pinned commit (AGENTS.md section 9)
ARG GEORG_INTERFACES_REF=ff549132eb5623d9664ebb21c947c263f5508fd6
RUN git clone https://github.com/autonohm/georg_interfaces \
 && git -C georg_interfaces checkout ${GEORG_INTERFACES_REF}

# make pib-backend available
ARG PIB_BACKEND_REF=ba7ea994b401fcc639831943db5a652e4ad3314d
RUN git clone https://github.com/pib-rocks/pib-backend /tmp/pib-backend \
 && git -C /tmp/pib-backend checkout ${PIB_BACKEND_REF} \
 && cp -r /tmp/pib-backend/ros_packages/datatypes /ws/datatypes \
 && rm -rf /tmp/pib-backend

# shared interfaces of this repo (packages/pkg_interfaces), passed in as build context "interfaces";
# copied last of the sources because they change most often
COPY --from=interfaces . /ws/pkg_interfaces
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && rosdep install --from-paths . --ignore-src -r -y

RUN /bin/bash -c "\
    source /opt/ros/${ROS_DISTRO}/setup.bash && \
    colcon build --symlink-install \
    "

RUN sed -i '/source/a source "/ws/install/setup.bash" --' /ros_entrypoint.sh
RUN echo "source /ws/install/setup.bash" >> /root/.bashrc

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
