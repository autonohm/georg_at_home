"""Scene objects as vision_msgs, for sim/objects and the simulated perception.

- to_detections: objects -> Detection3DArray (id = name, class, pose, box size)
- from_detections: Detection3DArray -> objects
"""

from builtin_interfaces.msg import Time
from vision_msgs.msg import Detection3D, Detection3DArray, ObjectHypothesisWithPose

from sim_worlds.scene_object import SceneObject


def to_detections(objects: list[SceneObject], frame: str, stamp: Time | None) -> Detection3DArray:
    """Packs objects into a detection array, each with score 1.

    Args:
        objects: Objects in the frame.
        frame: Frame of the positions, e.g. map.
        stamp: Time of the message; None leaves it zero.

    Returns:
        One detection per object, in the given order.
    """
    array = Detection3DArray(detections=[_detection(obj, frame, stamp) for obj in objects])
    array.header.frame_id = frame
    if stamp is not None:
        array.header.stamp = stamp
    return array


def from_detections(array: Detection3DArray) -> list[SceneObject]:
    """Unpacks the objects of a detection array made by to_detections.

    Args:
        array: Detections with id, one hypothesis and box size.

    Returns:
        The objects in message order.
    """
    objects = []
    for det in array.detections:
        p, q, size = det.bbox.center.position, det.bbox.center.orientation, det.bbox.size
        category = det.results[0].hypothesis.class_id
        box = (size.x, size.y, size.z)
        objects.append(SceneObject(det.id, category, p.x, p.y, p.z, box, (q.x, q.y, q.z, q.w)))
    return objects


def _detection(obj: SceneObject, frame: str, stamp: Time | None) -> Detection3D:
    detection = Detection3D()
    detection.header.frame_id = frame
    if stamp is not None:
        detection.header.stamp = stamp
    detection.id = obj.name
    hypothesis = ObjectHypothesisWithPose()
    hypothesis.hypothesis.class_id = obj.category
    hypothesis.hypothesis.score = 1.0
    position = hypothesis.pose.pose.position
    position.x, position.y, position.z = obj.x, obj.y, obj.z
    q = hypothesis.pose.pose.orientation
    q.x, q.y, q.z, q.w = obj.orientation
    detection.results = [hypothesis]
    detection.bbox.center = hypothesis.pose.pose
    detection.bbox.size.x, detection.bbox.size.y, detection.bbox.size.z = obj.size
    return detection
