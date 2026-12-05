# Object detection models of the pib-backend camera (ros-camera).
# A running model publishes its detections on /detections/<model_id>.

# pib stock model: YOLOv6n, 80 COCO classes (person, cup, chair, ...)
COCO_MODEL_ID = "yolov6n_coco_640x640"

# our own model: YOLOv8n, 26 household classes (apple, cup, pringles, ...).
# Not part of pib-backend: install it with
# packages/pkg_object_detection/pib_backend/install_into_pib_backend.sh
GEORG_MODEL_ID = "georg_yolov8n_26"


def detection_topic(model_id):
    return f"/detections/{model_id}"
