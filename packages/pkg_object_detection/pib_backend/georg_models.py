"""georg_at_home's own detection models for the pib-backend camera (ros-camera).

install_into_pib_backend.sh copies this file next to oak_d_lite/task_archives.py
in the ros-camera image and appends a call to register() to task_archives.py.
The pib-backend source tree itself is not changed.

The model file is the NN archive that Luxonis' converter produced from
Modell/best.pt (Modell/Konvertiertes_Model/best.rvc2.tar.xz): a superblob plus
config.json with the YOLO head. depthai builds the on-device YOLO parser from
that config, so the archive is used as it is.
"""
import json
import tarfile
from pathlib import Path

import depthai as dai

GEORG_MODEL_ID = "georg_yolov8n_26"
GEORG_INPUT_SIZE = (640, 640)

# Class-index order of the trained model (config.json of the archive).
# The camera turns a class index into a name with this list, so the order matters:
# create_georg_archive() refuses an archive whose list differs.
GEORG_LABELS = (
    "apple",
    "banana",
    "orange",
    "cup",
    "bowl",
    "fork",
    "knife",
    "spoon",
    "toothbrush",
    "toothpaste",
    "soap",
    "handcreme",
    "tissue",
    "sponge",
    "spongecloth",
    "dishwashertab",
    "cornflakes",
    "instantnoodles",
    "nuts",
    "crisps",
    "pringles",
    "redbull",
    "cola",
    "water",
    "milk",
    "icetea",
)


def _archive_labels(archive_path):
    with tarfile.open(archive_path, "r:xz") as archive:
        member = archive.extractfile("config.json")
        if member is None:
            raise ValueError(f"{archive_path} has no config.json")
        config = json.load(member)
    return tuple(config["model"]["heads"][0]["metadata"]["classes"])


def create_georg_archive(archive_path, cache_dir=None):
    """Return the model's NN archive; same signature as the stock builders."""
    archive_path = Path(archive_path)
    labels = _archive_labels(archive_path)
    if labels != GEORG_LABELS:
        raise ValueError(
            f"{archive_path} classes {labels} differ from GEORG_LABELS in georg_models.py"
        )
    archive = dai.NNArchive(str(archive_path))
    if (archive.getInputWidth(), archive.getInputHeight()) != GEORG_INPUT_SIZE:
        raise ValueError(f"{archive_path} has unexpected input dimensions")
    return archive


def register(archive_builders, model_labels):
    """Called from task_archives.py with its _ARCHIVE_BUILDERS and _MODEL_LABELS."""
    archive_builders[GEORG_MODEL_ID] = create_georg_archive
    model_labels[GEORG_MODEL_ID] = GEORG_LABELS
