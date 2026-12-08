"""Install the movable pib model, launch files and ROS entry points."""

import glob
import os

from setuptools import find_packages, setup

PACKAGE_NAME = "pib_model"


def model_files() -> list[tuple[str, list[str]]]:
    """Collect model files created during the image build.

    Returns:
        Data file entries preserving each model subdirectory.
    """
    out = []
    for path in glob.glob("model/**/*", recursive=True):
        if os.path.isfile(path):
            out.append((os.path.join("share", PACKAGE_NAME, os.path.dirname(path)), [path]))
    return out


setup(
    name=PACKAGE_NAME,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + PACKAGE_NAME]),
        ("share/" + PACKAGE_NAME, ["package.xml"]),
        ("share/" + PACKAGE_NAME + "/config", glob.glob("config/*.yaml")),
        ("share/" + PACKAGE_NAME + "/launch", glob.glob("launch/*.launch.py")),
    ]
    + model_files(),
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Lenny Kossyk",
    maintainer_email="271824205+lennykossyk@users.noreply.github.com",
    description="Movable pib on Georg for Lichtblick",
    license="Apache-2.0",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "pib_model_node = pib_model.model_node:main",
            "fake_pib_motors = pib_model.fake_motors_node:main",
            "convert_pib_model = pib_model.convert:main",
        ],
    },
)
