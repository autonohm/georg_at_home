"""Install rules of the ROS package task_manager."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE = "task_manager"

setup(
    name=PACKAGE,
    version="0.0.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + PACKAGE]),
        ("share/" + PACKAGE, ["package.xml"]),
        ("share/" + PACKAGE + "/config", glob("config/*.yaml")),
        ("share/" + PACKAGE + "/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Lenny Kossyk",
    maintainer_email="271824205+lennykossyk@users.noreply.github.com",
    description="Starts XML missions on the mission runner or runs RAI agent instructions.",
    license="Apache-2.0",
    extras_require={
        "test": [
            "pytest",
        ],
    },
    entry_points={
        "console_scripts": [
            "task_manager = task_manager.spin:main",
        ],
    },
)
