"""Install rules of the ROS package object_memory."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE = "object_memory"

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
    description="Perception for the brain: object memory of everything Georg has seen, in map.",
    license="Apache-2.0",
    entry_points={"console_scripts": [f"object_memory_node = {PACKAGE}.object_memory_node:main"]},
)
