# Stage 1: export our YOLO model (pkg_object_detection/Modell/best.pt) to ONNX for yolo_ros.
FROM georg-ros:jazzy AS model

# own venv: pip must not touch Debian's numpy of the ROS image
RUN apt-get update && apt-get install -y --no-install-recommends python3-venv libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/export \
    && /opt/export/bin/pip install --no-cache-dir \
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
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && git clone https://github.com/mgonzs13/yolo_ros.git /ws/yolo_ros_src \
    && git -C /ws/yolo_ros_src checkout -q "$YOLO_ROS_COMMIT"

RUN source /ws/install/setup.bash && apt-get update \
    && rosdep install --from-paths /ws/yolo_ros_src --ignore-src -r -y \
    && rm -rf /var/lib/apt/lists/*

# CPU build; the vendor package downloads its pinned ONNX Runtime release
RUN source /ws/install/setup.bash \
    && colcon build --packages-up-to yolo_ros --cmake-args -DCMAKE_BUILD_TYPE=Release

COPY --from=model /export/georg_yolov8n_26.onnx /ws/model/georg_yolov8n_26.onnx

COPY ./camera_perception /ws/camera_perception
RUN source /ws/install/setup.bash && apt-get update \
    && rosdep install --from-paths camera_perception --ignore-src -r -y \
    && rm -rf /var/lib/apt/lists/*
RUN source /ws/install/setup.bash && colcon build --packages-select camera_perception

ENTRYPOINT ["/ros_entrypoint.sh"]
CMD ["bash"]
