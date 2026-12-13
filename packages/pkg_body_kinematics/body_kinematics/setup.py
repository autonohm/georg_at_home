"""Install rules of the ROS package body_kinematics."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE = "body_kinematics"

setup(
    name=PACKAGE,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{PACKAGE}"]),
        (f"share/{PACKAGE}", ["package.xml"]),
        (f"share/{PACKAGE}/config", glob("config/*")),
        (f"share/{PACKAGE}/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Lenny Kossyk",
    description="Arm capability: reachability of a palm pose and moving a palm there.",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            f"arm_node = {PACKAGE}.arm_node:main",
            f"footprint_node = {PACKAGE}.footprint_node:main",
        ]
    },
)
