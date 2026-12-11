"""Install rules of the ROS package camera_perception."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE = "camera_perception"

setup(
    name=PACKAGE,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{PACKAGE}"]),
        (f"share/{PACKAGE}", ["package.xml"]),
        (f"share/{PACKAGE}/config", glob("config/*.yaml")),
        (f"share/{PACKAGE}/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Lenny Kossyk",
    description="Perception from the camera: our YOLO model with depth as perception interfaces.",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            f"camera_perception_node = {PACKAGE}.camera_perception_node:main",
        ]
    },
)
