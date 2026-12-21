# syntax=docker/dockerfile:1
# sim_cameras: slow layers first, code last: a code change (also in sim_worlds, compose
# additional_contexts) rebuilds only the last three steps. Default: MuJoCo, CPU
# rendering. With --build-arg CAMERA_DEPS=deps_splat (compose.splat.yaml) plus PyTorch and gsplat
# for images from 3D Gaussian Splatting scenes.
ARG CAMERA_DEPS=deps
# apt and pip download into cache mounts of BuildKit: when a layer has to be built again, its
# packages (PyTorch ~2.5 GB) come from there instead of the internet (docs.docker.com/build/cache)

# gsplat compiled ahead of time, so the image needs no CUDA compiler. TORCH_CUDA_ARCH_LIST: GTX
# 1080 Ti (6.1) and newer desktop GPUs; the Jetson Thor (aarch64) needs its own base (PLAN P6).
# Pascal (< 7.0) lacks cg::labeled_partition, used only by the training gradients: there a
# one-thread tile sums per thread instead (same result); 7.0 and newer keep the original code.
FROM nvidia/cuda:12.6.3-devel-ubuntu24.04 AS gsplat_wheel
ENV DEBIAN_FRONTEND=noninteractive PIP_BREAK_SYSTEM_PACKAGES=1 TORCH_CUDA_ARCH_LIST="6.1;7.5;8.6;8.9"
RUN rm -f /etc/apt/apt.conf.d/docker-clean
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked --mount=type=cache,target=/root/.cache/pip \
    apt-get update && apt-get install -y --no-install-recommends python3-pip python3-dev ninja-build \
    && python3 -m pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu126 \
    && python3 -m pip download --no-deps --no-binary gsplat -d /src gsplat==1.5.3 \
    && tar xzf /src/gsplat-1.5.3.tar.gz -C /src \
    && sed -i -E 's/^(\s*)auto (warp_group_[gc]) = cg::labeled_partition\(warp, ([a-z]+)\);/#if __CUDA_ARCH__ >= 700\n\1auto \2 = cg::labeled_partition(warp, \3);\n#else\n\1auto \2 = cg::tiled_partition<1>(warp);\n#endif/' \
        /src/gsplat-1.5.3/gsplat/cuda/csrc/*.cu \
    && test "$(grep -c 'tiled_partition<1>' /src/gsplat-1.5.3/gsplat/cuda/csrc/*.cu | awk -F: '{s+=$2} END {print s}')" = 8 \
    && python3 -m pip wheel --no-deps --no-build-isolation -w /wheels /src/gsplat-1.5.3

FROM georg-ros:jazzy AS deps
SHELL ["/bin/bash", "-c"]
WORKDIR /ws
RUN rm -f /etc/apt/apt.conf.d/docker-clean
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked --mount=type=cache,target=/root/.cache/pip \
    apt-get update && apt-get install -y --no-install-recommends python3-pip libegl1 libopengl0 libegl-mesa0 libgl1-mesa-dri \
    && python3 -m pip install --break-system-packages mujoco==3.16.0
COPY --from=sim_worlds package.xml /tmp/sim_worlds/package.xml
COPY package.xml /tmp/sim_cameras/package.xml
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update && rosdep install --from-paths /tmp/sim_worlds /tmp/sim_cameras --ignore-src -y

FROM deps AS deps_splat
COPY --from=gsplat_wheel /wheels /tmp/wheels
RUN --mount=type=cache,target=/root/.cache/pip python3 -m pip install --break-system-packages torch==2.7.1 \
        --index-url https://download.pytorch.org/whl/cu126 \
    && python3 -m pip install --break-system-packages /tmp/wheels/gsplat-*.whl \
        gaussian_renderer==0.2.0 jaxtyping==0.3.11 plyfile==1.1.2 scipy==1.15.3 trimesh==5.2.4 \
    && rm -rf /tmp/wheels
# gaussian_renderer moves objects with torch.compile; Triton does not run on GPUs older than
# compute capability 7.0 (GTX 1080 Ti), plain PyTorch does
ENV TORCHDYNAMO_DISABLE=1

FROM ${CAMERA_DEPS} AS sim_cameras
# 3D scans the cameras draw objects with (sim_cameras.overlay): Google Scanned Objects (CC-BY 4.0,
# Google LLC) in the MuJoCo port kevinzakka/mujoco_scanned_objects (MIT), pinned; visual mesh only
ARG GSO_REF=6ff8d275cebfd5b47e49685e3cfbe64b20e49a3c
RUN for m in Room_Essentials_Mug_White_Yellow Threshold_Bead_Cereal_Bowl_White \
        Vans_Cereal_Honey_Nut_Crunch_11_oz_box Big_O_Sponges_Assorted_Cellulose_12_pack; do \
      mkdir -p "/root/objects/$m" && for f in model.obj texture.png; do \
        python3 -c "import sys, urllib.request; urllib.request.urlretrieve(*sys.argv[1:])" \
          "https://raw.githubusercontent.com/kevinzakka/mujoco_scanned_objects/$GSO_REF/models/$m/$f" \
          "/root/objects/$m/$f"; \
      done; \
    done
COPY --from=sim_worlds . /ws/sim_worlds
COPY . /ws/sim_cameras
RUN source /ws/install/setup.bash && colcon build --packages-select sim_worlds sim_cameras

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
