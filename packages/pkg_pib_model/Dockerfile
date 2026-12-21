# syntax=docker/dockerfile:1
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
    ros-jazzy-robot-state-publisher ros-jazzy-joint-state-publisher ros-jazzy-xacro curl unzip \
    python3-pip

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

# physics model for simulators: pib.control.urdf and its meshes of pib-3d, pinned (AGPL,
# like the release above: only in the image and the volume georg_robot_model, never in git)
ARG PIB_3D_COMMIT=081bbc3fe2c568ddc1a1e14fff4be91ddd9a6fd0
RUN --mount=type=cache,target=/root/.cache/pip python3 -m pip install --break-system-packages trimesh==4.5.3
RUN mkdir -p /tmp/pib3d/glb /tmp/pib3d/obj && cd /tmp/pib3d \
    && raw="https://raw.githubusercontent.com/pib-rocks/pib-3d/${PIB_3D_COMMIT}" \
    && curl -sSL --fail -o pib.control.urdf "$raw/urdf/pib.control.urdf" \
    && grep -o 'package://pib/meshes/[^"]*' pib.control.urdf | sort -u | sed 's#package://pib/meshes/##' \
       | xargs -P 8 -I{} curl -sSL --fail -o glb/{} "$raw/meshes/{}" \
    && python3 -c "import pathlib, trimesh; [trimesh.load(p, force='mesh').export(f'obj/{p.stem}.obj') for p in pathlib.Path('glb').glob('*.glb')]"

COPY ./pib_model /ws/pib_model
RUN cd /ws/pib_model && python3 -m pib_model.convert /tmp/model model

# no --symlink-install: the bridge image copies the installed package
RUN source /ws/install/setup.bash && colcon build --packages-select georg_description pib_model
RUN source /ws/install/setup.bash && cd /ws/pib_model \
    && xacro /ws/install/georg_description/share/georg_description/urdf/tortenguss.urdf.xacro > /tmp/georg.urdf \
    && python3 -m pib_model.physics /tmp/georg.urdf /tmp/pib3d config/params.yaml /ws/georg_robot_model \
    && cp model/mapping.json config/pib_limits.yaml config/pib_poses.yaml /ws/georg_robot_model/ \
    && PIB_3D_DIR=/tmp/pib3d PIB_MODEL_DIR=/ws/pib_model/model python3 -m pytest -q pib_model/test_physics.py

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
