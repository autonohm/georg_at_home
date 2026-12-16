# syntax=docker/dockerfile:1
# Stage 1: export our YOLO model (pkg_object_detection/Modell/best.pt) to ONNX for yolo_ros.
# plain ROS image, not georg-ros: the export (PyTorch, ~GB) stays cached when the base image changes
FROM ros:jazzy AS model
RUN rm -f /etc/apt/apt.conf.d/docker-clean

# own venv: pip must not touch Debian's numpy of the ROS image
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked --mount=type=cache,target=/root/.cache/pip \
    apt-get update && apt-get install -y --no-install-recommends python3-venv libgl1 libglib2.0-0 \
    && python3 -m venv /opt/export \
    && /opt/export/bin/pip install \
       --extra-index-url https://download.pytorch.org/whl/cpu \
       torch==2.15.0+cpu torchvision==0.29.2+cpu ultralytics==8.4.233 onnx==1.23.2 onnxslim==0.1.99

WORKDIR /export
COPY --from=model_src best.pt georg_yolov8n_26.pt
# class names go into the ONNX metadata; yolo_ros reads them from there
RUN /opt/export/bin/yolo export model=georg_yolov8n_26.pt format=onnx imgsz=640 opset=17 simplify=True

# Stage 2: yolo_ros (MIT, C++ with ONNX Runtime) and the perception adapter.
FROM georg-ros:jazzy

SHELL ["/bin/bash", "-c"]
WORKDIR /ws

ARG YOLO_ROS_COMMIT=0d46e29d589f19fa12463b9255265cddb8f07977
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get update && apt-get install -y --no-install-recommends git \
    && git clone https://github.com/mgonzs13/yolo_ros.git /ws/yolo_ros_src \
    && git -C /ws/yolo_ros_src checkout -q "$YOLO_ROS_COMMIT"

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update \
    && rosdep install --from-paths /ws/yolo_ros_src --ignore-src -r -y

# CPU build; the vendor package downloads its pinned ONNX Runtime release
RUN source /ws/install/setup.bash \
    && colcon build --packages-up-to yolo_ros --cmake-args -DCMAKE_BUILD_TYPE=Release

COPY --from=model /export/georg_yolov8n_26.onnx /ws/model/georg_yolov8n_26.onnx

# package.xml first: a code change does not run rosdep again
COPY ./object_detection/package.xml /ws/object_detection/package.xml
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    source /ws/install/setup.bash && apt-get update \
    && rosdep install --from-paths object_detection --ignore-src -r -y
COPY ./object_detection /ws/object_detection
RUN source /ws/install/setup.bash && colcon build --packages-select object_detection

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
