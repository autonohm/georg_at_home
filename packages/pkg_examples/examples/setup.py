"""Install rules of the ROS package examples."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE = "examples"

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
    description="Reference package: one topic example and one cancellable action example.",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            f"grasp_hand_selector_node = {PACKAGE}.grasp_hand_selector_node:main",
            f"countdown_server_node = {PACKAGE}.countdown_server_node:main",
            f"countdown_client_node = {PACKAGE}.countdown_client_node:main",
        ],
    },
)
