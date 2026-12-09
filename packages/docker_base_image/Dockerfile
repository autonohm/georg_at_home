FROM ros:jazzy

WORKDIR /ws

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

RUN apt-get update && apt-get install --no-install-recommends -y \
    ros-${ROS_DISTRO}-diagnostics

# clone directly into ws folder, src folder is optional; pinned commit (AGENTS.md section 9)
ARG GEORG_INTERFACES_REF=ff549132eb5623d9664ebb21c947c263f5508fd6
RUN git clone https://github.com/autonohm/georg_interfaces \
 && git -C georg_interfaces checkout ${GEORG_INTERFACES_REF}

# shared interfaces of this repo (packages/pkg_interfaces), passed in as build context "interfaces"
COPY --from=interfaces . /ws/pkg_interfaces

# make pib-backend available
ARG PIB_BACKEND_REF=ba7ea994b401fcc639831943db5a652e4ad3314d
RUN git clone https://github.com/pib-rocks/pib-backend /tmp/pib-backend \
 && git -C /tmp/pib-backend checkout ${PIB_BACKEND_REF} \
 && cp -r /tmp/pib-backend/ros_packages/datatypes /ws/datatypes \
 && rm -rf /tmp/pib-backend

RUN rosdep install --from-paths . --ignore-src -r -y && \
    rm -rf /var/lib/apt/lists/*

RUN /bin/bash -c "\
    source /opt/ros/${ROS_DISTRO}/setup.bash && \
    colcon build --symlink-install \
    "

RUN sed -i '/source/a source "/ws/install/setup.bash" --' /ros_entrypoint.sh
RUN echo "source /ws/install/setup.bash" >> /root/.bashrc

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
