"""Install rules of the ROS package pib_bridge."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE = "pib_bridge"

setup(
    name=PACKAGE,
    version="0.2.0",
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
    description="Bridge between Georg's stack and pib-backend: speech, listen, poses on the robot.",
    license="Apache-2.0",
    entry_points={"console_scripts": [f"pib_bridge_node = {PACKAGE}.bridge_node:main"]},
)
