# syntax=docker/dockerfile:1
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-robot-state-publisher ros-jazzy-joint-state-publisher ros-jazzy-xacro curl unzip

# Georg's base model (Sam, until 13.12. its own package pkg_urdf), pinned: add base_scan, 2026-10-08
ARG GEORG_DESCRIPTION_COMMIT=2586a9414ef5ca9548ad1c3b648d155f93a053d6
RUN git clone https://github.com/autonohm/georg_description.git /ws/georg_description \
    && git -C /ws/georg_description checkout ${GEORG_DESCRIPTION_COMMIT}

# pib web model (the one Cerebra shows) from the pib-3d release, same pin as pib-backend
# (robot_model_version.txt). Not in this repo: license of pib-3d unclear (repo AGPL-3.0,
# package.xml "Proprietary"), and a new model version only needs a new pin.
ARG PIB_MODEL_VERSION=v0.11.6
ARG PIB_MODEL_SHA256=7954575a4bca8942a074abfebd9744e0ead5e6e20bf99a310e82b50c680cc251
# downloaded before the code is copied: a code change does not download it again
RUN curl -sSL --fail -o /tmp/model.zip \
      "https://github.com/pib-rocks/pib-3d/releases/download/${PIB_MODEL_VERSION}/robot-model-${PIB_MODEL_VERSION}.zip" \
    && echo "${PIB_MODEL_SHA256}  /tmp/model.zip" | sha256sum -c - \
    && mkdir -p /tmp/model && unzip -q /tmp/model.zip -d /tmp/model && rm /tmp/model.zip

COPY ./pib_model /ws/pib_model
RUN cd /ws/pib_model && python3 -m pib_model.convert /tmp/model model

# no --symlink-install: the bridge image copies the installed package
RUN source /ws/install/setup.bash && colcon build --packages-select georg_description pib_model

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
