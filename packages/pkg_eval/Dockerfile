# syntax=docker/dockerfile:1
# Evaluation rig on top of the task manager image: Georg's agent code and RAI are already in it
# (compose passes the task_manager service image as "task_manager_image").
FROM task_manager_image

SHELL ["/bin/bash", "-c"]

WORKDIR /ws

# rai_bench imports its manipulation benchmark too, which needs OpenCV (GL, GLib), cv_bridge,
# tf_transformations, rai_perception (torch, GroundingDINO) and rai_interfaces; CPU torch is enough
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libglib2.0-0t64 git ros-jazzy-cv-bridge ros-jazzy-tf-transformations
RUN --mount=type=cache,target=/root/.cache/pip \
    python3 -m pip install --break-system-packages \
    --index-url https://download.pytorch.org/whl/cpu torch==2.3.1 torchvision==0.18.1
# rai_bench 0.1.2 on PyPI needs rai_open_set_vision, which is not published; 0.5.0 from git.
# pyarrow 17: newer ones need NumPy 2, torch 2.3 and scikit-learn < 1.4 keep NumPy 1
RUN --mount=type=cache,target=/root/.cache/pip \
    python3 -m pip install --break-system-packages \
    rai-perception==0.3.0 rai-sim==0.0.2 streamlit==1.68.0 \
    gitpython==3.2.1 pyarrow==17.0.0 \
    "git+https://github.com/RobotecAI/rai.git@0b19ba94a1c6420113b4767396b588e02f53656f#subdirectory=src/rai_bench"
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    git clone https://github.com/RobotecAI/rai_interfaces.git /ws/rai_interfaces && \
    git -C /ws/rai_interfaces checkout ef32ae0175ca1fb89f845b4219e12b6c29d940e1 && \
    apt-get update && source /ws/install/setup.bash && \
    rosdep install --from-paths /ws/rai_interfaces --ignore-src -r -y

# the Streamlit page of rai_bench reads ./src/rai_bench/rai_bench/experiments
RUN mkdir -p /view/src/rai_bench/rai_bench && \
    ln -s /results/bench /view/src/rai_bench/rai_bench/experiments

# change this variable to trick docker cache into rebuilding
ENV REBUILD=1

COPY ./evaluation /ws/evaluation

RUN /ros_entrypoint.sh bash -c 'colcon build --base-paths /ws/rai_interfaces /ws/evaluation \
    --install-base /opt/evaluation --symlink-install'
RUN sed -i '/^exec/i source "/opt/evaluation/local_setup.bash"' /ros_entrypoint.sh

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
