"""Install rules of the ROS package drive."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE = "drive"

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
    description="Georg's drive chain: twist_mux, acceleration and speed limit, EduArt driver.",
    license="MIT",
    entry_points={
        "console_scripts": [
            f"twist_limiter_node = {PACKAGE}.twist_limiter_node:main",
            f"joy_idle_filter_node = {PACKAGE}.joy_idle_filter_node:main",
        ],
    },
)
